import asyncio
import base64
import io
from functools import lru_cache
from threading import Lock
import wave

import httpx

from app.core.config import settings


class SpeechUnavailable(RuntimeError):
    pass


def _provider_http_error(service: str, error: httpx.HTTPStatusError) -> SpeechUnavailable:
    """Return a short provider reason without exposing request headers or credentials."""
    response = error.response
    try:
        body = response.json()
        error_code = body.get("err_code")
        error_message = body.get("err_msg") or body.get("message")
        detail = f"{error_code}: {error_message}" if error_code and error_message else error_message or error_code or ""
    except (ValueError, AttributeError):
        detail = ""
    if not detail:
        detail = response.text[:180].strip()
    suffix = f": {detail}" if detail else ""
    return SpeechUnavailable(f"{service} rejected the request (HTTP {response.status_code}){suffix}")


@lru_cache(maxsize=1)
def _load_whisper_model():
    """Load the small multilingual model only on the first voice request."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise SpeechUnavailable("Local speech recognition is not installed in this backend environment.") from error
    return WhisperModel(
        settings.whisper_model,
        device="cpu",
        compute_type="int8",
        cpu_threads=settings.whisper_cpu_threads,
        download_root=settings.whisper_model_directory,
    )


_transcription_lock = Lock()

# One child-friendly conversational voice per supported Deepgram TTS language.
# The provider's language catalog is larger than this application's evaluated set.
_DEEPGRAM_VOICES = {
    "en": "flux-priya-en", "bn": "flux-afsana-bn", "bg": "flux-desislava-bg", "ca": "flux-jordi-ca",
    "zh": "flux-bo-zh", "hr": "flux-dalibor-hr", "cs": "flux-jakub-cs", "da": "flux-pernille-da",
    "nl": "flux-anouk-nl", "et": "flux-triin-et", "fi": "flux-kirsi-fi", "fr": "flux-camille-fr",
    "de": "flux-janine-de", "el": "flux-kostas-el", "gu": "flux-bhavna-gu", "hi": "flux-anjali-hi",
    "hu": "flux-eszter-hu", "id": "flux-dewi-id", "it": "flux-angela-it", "ja": "flux-ayumi-ja",
    "kn": "flux-manjunath-kn", "ko": "flux-eunji-ko", "lv": "flux-agnese-lv", "lt": "flux-goda-lt",
    "ms": "flux-haziq-ms", "mr": "flux-pooja-mr", "no": "flux-ida-no", "pl": "flux-ewa-pl",
    "pt": "flux-bianca-pt", "ro": "flux-ioana-ro", "ru": "flux-natalia-ru", "sk": "flux-dominika-sk",
    "sl": "flux-katja-sl", "es": "flux-carmen-es", "sv": "flux-axel-sv", "tl": "flux-trisha-tl",
    "ta": "flux-kavya-ta", "te": "flux-sravani-te", "tr": "flux-dilek-tr", "uk": "flux-denys-uk",
    "ur": "flux-ambreen-ur", "vi": "flux-hoa-vi",
}


def _decode_audio(audio_bytes: bytes):
    """Decode browser-recorded audio into mono 16 kHz samples for Whisper."""
    try:
        import av
        import numpy as np

        container = av.open(io.BytesIO(audio_bytes), mode="r")
        stream = next((item for item in container.streams if item.type == "audio"), None)
        if stream is None:
            raise SpeechUnavailable("No audio track was found in this recording.")
        resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
        chunks = []
        total_samples = 0
        for frame in container.decode(stream):
            for converted in resampler.resample(frame):
                samples = converted.to_ndarray().reshape(-1)
                total_samples += samples.size
                if total_samples > 16000 * 90:
                    raise SpeechUnavailable("Please keep voice questions under 90 seconds.")
                chunks.append(samples)
        for converted in resampler.resample(None):
            chunks.append(converted.to_ndarray().reshape(-1))
        if not chunks:
            raise SpeechUnavailable("No speech audio was found. Please record your question again.")
        return np.concatenate(chunks).astype(np.float32, copy=False)
    except SpeechUnavailable:
        raise
    except Exception as error:
        raise SpeechUnavailable("This audio format could not be read. Please record again in your browser.") from error


def _script_language(transcript: str, detected_language: str) -> str | None:
    """Use clear script evidence to correct common language-ID mistakes."""
    letters = [character for character in transcript if character.isalpha()]
    if not letters:
        return None
    scripts = (
        ("ar", 0x0600, 0x06FF, {"ar", "ur", "fa"}),
        ("bn", 0x0980, 0x09FF, {"bn", "as"}),
        ("pa", 0x0A00, 0x0A7F, {"pa"}),
        ("gu", 0x0A80, 0x0AFF, {"gu"}),
        ("or", 0x0B00, 0x0B7F, {"or"}),
        ("ta", 0x0B80, 0x0BFF, {"ta"}),
        ("te", 0x0C00, 0x0C7F, {"te"}),
        ("kn", 0x0C80, 0x0CFF, {"kn"}),
        ("ml", 0x0D00, 0x0D7F, {"ml"}),
        ("hi", 0x0900, 0x097F, {"hi", "mr", "ne", "sa", "sd"}),
    )
    for default_code, first, last, related_codes in scripts:
        count = sum(first <= ord(character) <= last for character in letters)
        if count >= 3 and count / len(letters) >= 0.2:
            return detected_language if detected_language in related_codes else default_code
    return None


def _has_telugu_text(transcript: str) -> bool:
    """Require some Telugu-script evidence before trusting a Telugu transcript."""
    return sum(0x0C00 <= ord(character) <= 0x0C7F for character in transcript) >= 3


def _transcribe_audio(audio_bytes: bytes, language_hint: str | None = None) -> tuple[str, str, float | None, str]:
    audio = _decode_audio(audio_bytes)
    with _transcription_lock:
        model = _load_whisper_model()
        segments, info = model.transcribe(
            audio,
            # Beam search compares several likely word sequences instead of
            # committing to the first guess. It costs a little extra CPU but
            # stays on the already loaded Tiny model and needs no new download.
            beam_size=5,
            language=language_hint,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        transcript = " ".join(segment.text.strip() for segment in segments).strip()
    recognized_letter_count = sum(character.isalpha() for character in transcript)
    if not transcript or recognized_letter_count < 3:
        raise SpeechUnavailable("I could not hear a clear question. Please speak a little louder and try again.")
    if (language_hint == "te" or info.language == "te") and not _has_telugu_text(transcript):
        raise SpeechUnavailable(
            "I detected Telugu speech but could not transcribe the Telugu words clearly. Please record again or check the language selection."
        )
    if language_hint:
        script_language = _script_language(transcript, language_hint)
        if script_language and script_language != language_hint:
            raise SpeechUnavailable(
                f"The words were not recognized as {language_hint}. Please check the speech-language selection and try again."
            )
        return transcript, language_hint, None, "selected"
    script_language = _script_language(transcript, info.language)
    if script_language:
        return transcript, script_language, None, "script"
    return transcript, info.language, float(info.language_probability), "model"


def _service_id(task: str, language: str) -> str | None:
    table = {
        "asr": {"en": settings.bhashini_en_asr_service_id, "te": settings.bhashini_te_asr_service_id},
        "tts": {"en": settings.bhashini_en_tts_service_id, "te": settings.bhashini_te_tts_service_id},
    }
    return table.get(task, {}).get(language)


async def _call_bhashini(task: str, config: dict, input_data: dict, timeout: float = 35) -> dict:
    if not settings.bhashini_inference_api_key:
        raise SpeechUnavailable("BHASHINI speech service is not configured. Add its inference key to your local .env file.")
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                settings.bhashini_inference_url,
                headers={"Authorization": settings.bhashini_inference_api_key, "Accept": "application/json"},
                json={"pipelineTasks": [{"taskType": task, "config": config}], "inputData": input_data},
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise SpeechUnavailable("BHASHINI speech service did not return a valid response. Check service IDs and account limits.") from error


async def synthesize(text: str, language: str) -> tuple[str, str]:
    if settings.tts_provider == "deepgram":
        if not settings.deepgram_api_key:
            raise SpeechUnavailable("Deepgram speech output is selected but DEEPGRAM_API_KEY is not configured on the backend.")
        voice = _DEEPGRAM_VOICES.get(language.split("-")[0].lower())
        if not voice:
            raise SpeechUnavailable(f"No configured Deepgram speaking voice is available for language '{language}'.")
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                response = await client.post(
                    settings.deepgram_tts_url,
                    params={"model": voice, "encoding": "mp3", "speed": "1.1"},
                    headers={"Authorization": f"Token {settings.deepgram_api_key}", "Content-Type": "application/json"},
                    json={"text": text},
                )
                response.raise_for_status()
                audio_bytes = response.content
        except httpx.HTTPStatusError as error:
            raise _provider_http_error("Deepgram speech output", error) from error
        except httpx.HTTPError as error:
            raise SpeechUnavailable("Deepgram could not generate speech. Check its API key, language voice, and account credits.") from error
        if not audio_bytes:
            raise SpeechUnavailable("Deepgram returned no audio for this reply.")
        return base64.b64encode(audio_bytes).decode("ascii"), "audio/mpeg"

    service_id = _service_id("tts", language)
    if not service_id:
        raise SpeechUnavailable(f"BHASHINI TTS is not configured for language '{language}'.")
    response = await _call_bhashini(
        "tts",
        {"language": {"sourceLanguage": language}, "serviceId": service_id, "audioFormat": "wav", "encoding": "base64", "samplingRate": 22050},
        {"input": [{"source": text}]},
    )
    audio = response.get("pipelineResponse", [{}])[0].get("audio") or []
    encoded = audio[0].get("audioContent") if audio else None
    if not isinstance(encoded, str) or not encoded:
        raise SpeechUnavailable("BHASHINI returned no audio for this request.")
    return encoded, "audio/wav"


async def transcribe(audio_bytes: bytes, language_hint: str | None = None, content_type: str | None = None) -> tuple[str, str, float | None, str]:
    """Transcribe with a configured hosted API or the local Whisper fallback."""
    if settings.speech_provider == "deepgram":
        return await _transcribe_deepgram(audio_bytes, language_hint, content_type)
    if settings.speech_provider == "huggingface":
        return await _transcribe_huggingface(audio_bytes, language_hint)
    try:
        return await asyncio.to_thread(_transcribe_audio, audio_bytes, language_hint)
    except SpeechUnavailable:
        raise
    except Exception as error:
        raise SpeechUnavailable("Local speech recognition could not process this recording.") from error


async def _transcribe_huggingface(audio_bytes: bytes, language_hint: str | None = None) -> tuple[str, str, float | None, str]:
    """Call Hugging Face's hosted multilingual Whisper endpoint; credentials stay server-side."""
    if not settings.huggingface_token:
        raise SpeechUnavailable("Hosted speech recognition is selected but HUGGINGFACE_TOKEN is not configured on the backend.")
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                settings.huggingface_asr_url,
                headers={"Authorization": f"Bearer {settings.huggingface_token}", "Content-Type": "application/octet-stream", "Accept": "application/json"},
                content=audio_bytes,
            )
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise SpeechUnavailable("Hosted speech recognition did not return a valid response. Check the Hugging Face token, model access, and account credits.") from error
    transcript = result.get("text", "").strip() if isinstance(result, dict) else ""
    if sum(character.isalpha() for character in transcript) < 3:
        raise SpeechUnavailable("I could not hear a clear question. Please speak a little louder and try again.")
    script_language = _script_language(transcript, language_hint or "en")
    language = language_hint or script_language or "en"
    if language == "te" and not _has_telugu_text(transcript):
        raise SpeechUnavailable("I detected Telugu speech but could not transcribe the Telugu words clearly. Please record again.")
    return transcript, language, None, "script" if script_language else "api"


async def _transcribe_deepgram(audio_bytes: bytes, language_hint: str | None, content_type: str | None) -> tuple[str, str, float | None, str]:
    """Use Deepgram Nova-3 multilingual to transcribe and report detected language."""
    if not settings.deepgram_api_key:
        raise SpeechUnavailable("Deepgram speech recognition is selected but DEEPGRAM_API_KEY is not configured on the backend.")
    wav_audio = _audio_as_wav_bytes(audio_bytes)
    params: list[tuple[str, str]] = [("model", "nova-3"), ("language", "multi"), ("smart_format", "true")]
    if language_hint:
        params.append(("language_hint", language_hint))
    headers = {"Authorization": f"Token {settings.deepgram_api_key}", "Content-Type": "audio/wav"}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(settings.deepgram_stt_url, params=params, headers=headers, content=wav_audio)
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPStatusError as error:
        raise _provider_http_error("Deepgram transcription", error) from error
    except (httpx.HTTPError, ValueError) as error:
        raise SpeechUnavailable("Deepgram could not transcribe this recording. Check its API key and account credits.") from error
    try:
        alternative = payload["results"]["channels"][0]["alternatives"][0]
        transcript = alternative["transcript"].strip()
        detected = alternative.get("languages") or []
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise SpeechUnavailable("Deepgram returned an unexpected transcription response.") from error
    if sum(character.isalpha() for character in transcript) < 3:
        raise SpeechUnavailable("I could not hear a clear question. Please speak a little louder and try again.")
    language = (detected[0] if detected else None) or language_hint or _script_language(transcript, "en")
    if not language:
        raise SpeechUnavailable("I heard your words but could not identify the language. Choose a language and try again.")
    return transcript, language.split("-")[0].lower(), None, "api"


def _audio_as_wav_bytes(audio_bytes: bytes) -> bytes:
    """Normalize supported browser recordings to mono 16 kHz PCM WAV for hosted ASR."""
    import numpy as np

    samples = _decode_audio(audio_bytes)
    pcm_samples = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2", copy=False)
    output = io.BytesIO()
    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(16000)
        wav_file.writeframes(pcm_samples.tobytes())
    return output.getvalue()

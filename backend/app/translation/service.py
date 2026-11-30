import httpx

from app.core.config import settings


class TranslationUnavailable(RuntimeError):
    pass


async def translate_text(text: str, source_language: str, target_language: str) -> tuple[str, str]:
    """Use configured BHASHINI, or the already configured local Ollama model as a fallback."""
    service_id = settings.bhashini_en_te_service_id if (source_language, target_language) == ("en", "te") else settings.bhashini_te_en_service_id
    if settings.bhashini_inference_api_key and service_id:
        headers = {"Authorization": settings.bhashini_inference_api_key, "Accept": "application/json"}
        payload = {
            "pipelineTasks": [{"taskType": "translation", "config": {"language": {"sourceLanguage": source_language, "targetLanguage": target_language}, "serviceId": service_id}}],
            "inputData": {"input": [{"source": text}]},
        }
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(settings.bhashini_inference_url, json=payload, headers=headers)
                response.raise_for_status()
                result = response.json()
            pipeline = result.get("pipelineResponse", []) if isinstance(result, dict) else []
            translated = pipeline[0].get("output", [{}])[0].get("target") if pipeline else None
            if not isinstance(translated, str) or not translated.strip():
                raise TranslationUnavailable("BHASHINI returned no translated text for this request.")
            return translated.strip(), "BHASHINI"
        except (httpx.HTTPError, ValueError) as error:
            raise TranslationUnavailable("BHASHINI could not complete this translation. Check its service ID and account limits.") from error

    language_names = {"en": "English", "te": "Telugu"}
    source_name = language_names.get(source_language, source_language)
    target_name = language_names.get(target_language, target_language)
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "messages": [
            {"role": "system", "content": f"Translate the user's text from {source_name} into {target_name}. Return only the translation in the target language and script. Preserve the meaning and tone. Do not answer questions, add explanations, transliterate unless required by the target language, or include quotation marks."},
            {"role": "user", "content": text},
        ],
        "options": {"temperature": 0.1},
    }
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(f"{settings.ollama_base_url.rstrip('/')}/api/chat", json=payload)
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise TranslationUnavailable("Translation is unavailable. Start Ollama and make sure the configured tutor model is installed, or configure BHASHINI credentials and service IDs.") from error
    translated = result.get("message", {}).get("content") if isinstance(result, dict) else None
    if not isinstance(translated, str) or not translated.strip():
        raise TranslationUnavailable("The local model returned no translated text. Try a shorter phrase.")
    return translated.strip().strip('"'), f"Ollama · {settings.ollama_model}"

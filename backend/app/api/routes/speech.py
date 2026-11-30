from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.dependencies import require_roles
from app.models.entities import User
from app.schemas.learning import SpeechSynthesisRequest, SpeechSynthesisResponse
from app.speech.service import SpeechUnavailable, synthesize, transcribe

router = APIRouter(prefix="/speech", tags=["speech"])


class TranscriptResponse(BaseModel):
    transcript: str
    language: str
    language_probability: float | None
    language_source: str


@router.post("/transcribe", response_model=TranscriptResponse)
async def speech_to_text(
    file: UploadFile = File(...),
    language_hint: str | None = Form(None, pattern=r"^[a-z]{2,3}$"),
    _: User = Depends(require_roles("student")),
) -> TranscriptResponse:
    data = await file.read(10_000_001)
    if not data:
        raise HTTPException(status_code=422, detail="Audio file is empty")
    if len(data) > 10_000_000:
        raise HTTPException(status_code=413, detail="Audio must be smaller than 10 MB")
    try:
        text, language, probability, source = await transcribe(data, language_hint, file.content_type)
    except SpeechUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return TranscriptResponse(transcript=text, language=language, language_probability=probability, language_source=source)


@router.post("/synthesize", response_model=SpeechSynthesisResponse)
async def text_to_speech(payload: SpeechSynthesisRequest, _: User = Depends(require_roles("student"))) -> SpeechSynthesisResponse:
    try:
        audio, mime_type = await synthesize(payload.text, payload.language)
    except SpeechUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return SpeechSynthesisResponse(audio_base64=audio, mime_type=mime_type, language=payload.language)

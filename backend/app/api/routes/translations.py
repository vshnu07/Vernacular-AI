from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_roles
from app.database.session import get_db
from app.models.entities import Translation, User
from app.schemas.learning import TranslationRequest
from app.translation.service import TranslationUnavailable, translate_text

router = APIRouter(prefix="/translations", tags=["translation"])


@router.post("")
async def translate(payload: TranslationRequest, user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> dict[str, str | int]:
    if payload.source_language == payload.target_language:
        raise HTTPException(status_code=422, detail="Choose two different languages")
    try:
        translated, provider = await translate_text(payload.text, payload.source_language, payload.target_language)
    except TranslationUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    record = Translation(user_id=user.id, source_language=payload.source_language, target_language=payload.target_language, source_text=payload.text, translated_text=translated, provider=provider)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "source_language": record.source_language, "target_language": record.target_language, "source_text": record.source_text, "translated_text": translated, "provider": provider}


@router.get("/history")
def translation_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    records = db.scalars(select(Translation).where(Translation.user_id == user.id).order_by(Translation.created_at.desc()).limit(30)).all()
    return [{"id": item.id, "source_language": item.source_language, "target_language": item.target_language, "source_text": item.source_text, "translated_text": item.translated_text, "created_at": item.created_at} for item in records]

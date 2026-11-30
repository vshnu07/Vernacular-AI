from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.graph import learning_graph
from app.api.dependencies import require_roles
from app.database.session import get_db
from app.core.config import settings
from app.models.entities import AgentLog, Conversation, Message, StudentProfile, User
from app.schemas.learning import TutorRequest, TutorResponse

router = APIRouter(tags=["tutor"])


@router.get("/tutor/status")
async def tutor_status(user: User = Depends(require_roles("student"))) -> dict[str, str | bool]:
    """Report whether the configured local Ollama model is reachable and installed."""
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags")
            response.raise_for_status()
        installed = {
            model.get("name") or model.get("model")
            for model in response.json().get("models", [])
        }
        model_ready = settings.ollama_model in installed
        return {
            "connected": True,
            "model": settings.ollama_model,
            "model_installed": model_ready,
            "ready": model_ready,
            "message": "Tutor model is ready." if model_ready else "Ollama is running, but the configured model is not installed.",
        }
    except (httpx.HTTPError, ValueError, TypeError):
        return {
            "connected": False,
            "model": settings.ollama_model,
            "model_installed": False,
            "ready": False,
            "message": "Ollama is not reachable. Open the Ollama app and keep it running.",
        }


@router.post("/tutor/ask", response_model=TutorResponse)
def ask_tutor(payload: TutorRequest, user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> TutorResponse:
    conversation = db.get(Conversation, payload.conversation_id) if payload.conversation_id else None
    if payload.conversation_id and (conversation is None or conversation.user_id != user.id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    history: list[dict[str, str]] = []
    if conversation:
        previous = db.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.id.desc()).limit(6)).all()
        history = [{"role": message.role, "content": message.content} for message in reversed(previous)]
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    start = perf_counter()
    state = learning_graph.invoke({
        "message": payload.message.strip(),
        "language": payload.language,
        "mode": "tutor",
        "use_textbook": payload.use_textbook,
        "user_id": user.id,
        "grade": profile.grade if profile else 3,
        "history": history,
        "db": db,
    })
    elapsed_ms = int((perf_counter() - start) * 1000)
    if state.get("error") and state["error"] != "safe_redirect":
        raise HTTPException(status_code=503, detail=state["error"])
    if not conversation:
        conversation = Conversation(user_id=user.id, title=payload.message.strip()[:80])
        db.add(conversation)
        db.flush()
    db.add(Message(conversation_id=conversation.id, role="user", content=payload.message.strip(), language=payload.language))
    db.add(Message(conversation_id=conversation.id, role="assistant", content=state["answer"], language=payload.language))
    for agent_name in state.get("agents", []):
        db.add(AgentLog(user_id=user.id, agent_name=agent_name, action="educational_request", outcome="completed", duration_ms=elapsed_ms, summary="Workflow step completed; private reasoning is not stored."))
    db.commit()
    return TutorResponse(
        conversation_id=conversation.id,
        reply=state["answer"],
        language=payload.language,
        sources=[{"document_id": source["document_id"], "filename": source["filename"], "page": source["page"]} for source in state.get("sources", [])],
        agents=state.get("agents", []),
        recommendation=state.get("recommendation"),
    )


@router.get("/conversations")
def list_conversations(user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> list[dict]:
    conversations = db.scalars(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.created_at.desc()).limit(30)).all()
    return [{"id": item.id, "title": item.title, "created_at": item.created_at} for item in conversations]


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int, user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> dict:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user.id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = db.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.id)).all()
    return {"id": conversation.id, "title": conversation.title, "messages": [{"role": item.role, "content": item.content, "language": item.language, "created_at": item.created_at} for item in messages]}

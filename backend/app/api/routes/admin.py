from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.database.session import get_db
from app.models.entities import AgentLog, Document, User
from app.schemas.learning import AdminActivityResponse, AdminUserResponse, AdminUserStatusUpdate

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[AdminUserResponse])
def list_users(_: User = Depends(require_roles("admin")), limit: int = Query(default=100, ge=1, le=250), db: Session = Depends(get_db)) -> list[User]:
    """List account basics for administrators without exposing passwords or tokens."""
    return list(db.scalars(select(User).order_by(User.created_at.desc()).limit(limit)).all())


@router.patch("/users/{user_id}/status", response_model=AdminUserResponse)
def update_user_status(user_id: int, payload: AdminUserStatusUpdate, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)) -> User:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User account not found")
    if target.id == admin.id:
        raise HTTPException(status_code=422, detail="You cannot deactivate your own administrator account")
    if target.role == "admin":
        raise HTTPException(status_code=403, detail="Administrator accounts cannot be changed here")
    target.is_active = payload.is_active
    db.commit()
    db.refresh(target)
    return target


@router.get("/activity", response_model=list[AdminActivityResponse])
def list_agent_activity(_: User = Depends(require_roles("admin")), limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)) -> list[dict]:
    """Show operational event metadata, never prompt text or private model reasoning."""
    logs = db.scalars(select(AgentLog).order_by(AgentLog.created_at.desc()).limit(limit)).all()
    return [{"agent_name": item.agent_name, "action": item.action, "outcome": item.outcome, "duration_ms": item.duration_ms, "created_at": item.created_at} for item in logs]


@router.get("/metrics")
def admin_metrics(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)) -> dict[str, int]:
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    students = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    teachers = db.scalar(select(func.count(User.id)).where(User.role == "teacher")) or 0
    pending_documents = db.scalar(select(func.count(Document.id)).where(Document.status == "indexed", Document.approved.is_(False))) or 0
    agent_actions = db.scalar(select(func.count(AgentLog.id)).where(AgentLog.created_at >= datetime.now(timezone.utc) - timedelta(days=30))) or 0
    return {"total_users": total_users, "active_users": active_users, "students": students, "teachers": teachers, "pending_documents": pending_documents, "agent_actions_30_days": agent_actions}

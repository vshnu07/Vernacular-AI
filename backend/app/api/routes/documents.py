import json
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.core.config import settings
from app.database.session import get_db
from app.models.entities import Document, Subject, User
from app.rag.service import RAGUnavailable, extract_pdf, index_document, save_chunks

router = APIRouter(prefix="/documents", tags=["educational documents"])


class DocumentResponse(BaseModel):
    id: int
    filename: str
    grade: int
    subject_id: int | None
    status: str
    approved: bool
    page_count: int


def document_response(document: Document) -> DocumentResponse:
    return DocumentResponse(id=document.id, filename=document.filename, grade=document.grade, subject_id=document.subject_id, status=document.status, approved=document.approved, page_count=document.page_count)


def _can_manage(document: Document, user: User) -> None:
    if document.uploaded_by != user.id and user.role != "admin":
        raise HTTPException(status_code=404, detail="Document not found")


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    grade: int = Form(3, ge=1, le=5),
    subject_id: int | None = Form(None),
    user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf" or file.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=415, detail="Upload a PDF document")
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail=f"PDF must be smaller than {settings.max_upload_bytes // 1_000_000} MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="The uploaded file does not have a valid PDF header")
    if subject_id is not None and db.get(Subject, subject_id) is None:
        raise HTTPException(status_code=422, detail="Subject not found")
    try:
        pages, chunks = extract_pdf(data)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    safe_name = Path(file.filename).name[:240]
    upload_dir = Path(settings.upload_directory)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_path = upload_dir / f"{uuid4().hex}.pdf"
    stored_path.write_bytes(data)
    document = Document(uploaded_by=user.id, filename=safe_name, storage_path=str(stored_path), grade=grade, subject_id=subject_id, status="uploaded", page_count=len(pages), approved=False)
    db.add(document)
    db.commit()
    db.refresh(document)
    save_chunks(document.id, chunks)
    return document_response(document)


@router.get("", response_model=list[DocumentResponse])
def list_documents(user: User = Depends(require_roles("teacher", "admin")), db: Session = Depends(get_db)) -> list[DocumentResponse]:
    statement = select(Document).order_by(Document.created_at.desc())
    if user.role != "admin":
        statement = statement.where(Document.uploaded_by == user.id)
    return [document_response(item) for item in db.scalars(statement).all()]


@router.post("/{document_id}/index", response_model=DocumentResponse)
def create_document_index(document_id: int, user: User = Depends(require_roles("teacher", "admin")), db: Session = Depends(get_db)) -> DocumentResponse:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    _can_manage(document, user)
    chunk_file = Path("data/chunks") / f"{document_id}.json"
    if not chunk_file.exists():
        raise HTTPException(status_code=409, detail="Extracted text is missing; upload the document again")
    try:
        chunks = json.loads(chunk_file.read_text(encoding="utf-8"))
        index_document(document.id, document.filename, chunks)
    except RAGUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    document.status = "indexed"
    document.approved = False
    db.commit()
    db.refresh(document)
    return document_response(document)


@router.post("/{document_id}/approve", response_model=DocumentResponse)
def approve_document(document_id: int, user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)) -> DocumentResponse:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status != "indexed":
        raise HTTPException(status_code=409, detail="Index the document before approving it")
    document.approved = True
    db.commit()
    db.refresh(document)
    return document_response(document)

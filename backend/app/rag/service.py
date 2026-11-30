import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import fitz
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Document


class RAGUnavailable(RuntimeError):
    pass


def _numpy():
    try:
        import numpy
        return numpy
    except ImportError as error:
        raise RAGUnavailable("NumPy is missing. Install backend/requirements-ai.txt before indexing documents.") from error


def chunk_pages(pages: list[tuple[int, str]], chunk_size: int = 800, overlap: int = 120) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for page_number, raw_text in pages:
        text = " ".join(raw_text.split())
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start + chunk_size // 2, end)
                if boundary > start:
                    end = boundary
            excerpt = text[start:end].strip()
            if excerpt:
                chunks.append({"page": page_number, "text": excerpt})
            if end == len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks


def extract_pdf(data: bytes) -> tuple[list[tuple[int, str]], list[dict[str, Any]]]:
    try:
        with fitz.open(stream=data, filetype="pdf") as pdf:
            pages = [(index + 1, page.get_text("text")) for index, page in enumerate(pdf)]
    except Exception as error:
        raise ValueError("This PDF could not be opened. It may be encrypted or damaged.") from error
    chunks = chunk_pages(pages)
    if not chunks:
        raise ValueError("No selectable text was found. Image-only PDFs need OCR before they can be indexed.")
    return pages, chunks


def save_chunks(document_id: int, chunks: list[dict[str, Any]]) -> Path:
    chunk_dir = Path("data/chunks")
    chunk_dir.mkdir(parents=True, exist_ok=True)
    path = chunk_dir / f"{document_id}.json"
    path.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    return path


@lru_cache(maxsize=1)
def _embedder():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(settings.embedding_model, device="cpu")
    except ImportError as error:
        raise RAGUnavailable("Install backend/requirements-ai.txt to create the multilingual FAISS index.") from error


def _faiss():
    try:
        import faiss
        return faiss
    except ImportError as error:
        raise RAGUnavailable("FAISS is not installed. Install backend/requirements-ai.txt before indexing documents.") from error


def _index_path(document_id: int) -> Path:
    folder = Path(settings.vector_directory)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"document-{document_id}.faiss"


def index_document(document_id: int, filename: str, chunks: list[dict[str, Any]]) -> int:
    faiss = _faiss()
    np = _numpy()
    vectors = _embedder().encode([f"passage: {chunk['text']}" for chunk in chunks], batch_size=8, normalize_embeddings=True, convert_to_numpy=True)
    vectors = np.asarray(vectors, dtype="float32")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(_index_path(document_id)))
    metadata_path = _index_path(document_id).with_suffix(".json")
    metadata_path.write_text(json.dumps([{"filename": filename, **chunk} for chunk in chunks], ensure_ascii=False), encoding="utf-8")
    return int(index.ntotal)


def retrieve(query: str, grade: int, db: Session, top_k: int = 4) -> list[dict[str, Any]]:
    faiss = _faiss()
    np = _numpy()
    documents = db.scalars(select(Document).where(Document.grade == grade, Document.approved.is_(True), Document.status == "indexed")).all()
    if not documents:
        return []
    query_vector = _embedder().encode([f"query: {query}"], normalize_embeddings=True, convert_to_numpy=True)
    query_vector = np.asarray(query_vector, dtype="float32")
    matches: list[tuple[float, dict[str, Any]]] = []
    for document in documents:
        index_file = _index_path(document.id)
        metadata_file = index_file.with_suffix(".json")
        if not index_file.exists() or not metadata_file.exists():
            continue
        index = faiss.read_index(str(index_file))
        scores, ids = index.search(query_vector, min(top_k, index.ntotal))
        metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
        for score, chunk_id in zip(scores[0], ids[0], strict=False):
            if chunk_id >= 0 and float(score) >= 0.25:
                matches.append((float(score), {**metadata[int(chunk_id)], "document_id": document.id}))
    matches.sort(key=lambda item: item[0], reverse=True)
    return [item for _, item in matches[:top_k]]

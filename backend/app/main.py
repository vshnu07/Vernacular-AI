from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, auth, catalog, documents, educator, speech, tutor, translations
from app.core.config import settings
from app.database.session import SessionLocal
from app.models import entities  # noqa: F401 - registers models with SQLAlchemy metadata
from app.services.catalog import seed_catalog


@asynccontextmanager
async def lifespan(_: FastAPI):
    with SessionLocal() as db:
        seed_catalog(db)
    yield


app = FastAPI(title=settings.app_name, version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(catalog.router, prefix=settings.api_prefix)
app.include_router(educator.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)
app.include_router(tutor.router, prefix=settings.api_prefix)
app.include_router(translations.router, prefix=settings.api_prefix)
app.include_router(documents.router, prefix=settings.api_prefix)
app.include_router(speech.router, prefix=settings.api_prefix)


@app.get("/api/v1/health")
def health_check() -> dict[str, str]:
    """Return a small response so the frontend can check API connectivity."""
    return {"status": "ok", "service": "vernacular-ai-api"}

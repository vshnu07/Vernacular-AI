"""Vercel's supported FastAPI entrypoint; app logic remains in app.main."""

from app.main import app

__all__ = ["app"]

"""LearnPath AI FastAPI application entrypoint."""

from __future__ import annotations

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    admin,
    auth,
    documents,
    learning_paths,
    performance,
    profile,
    quizzes,
    resources,
    subjects,
    tutor,
)
from app.core.cache import cache
from app.core.config import settings
from app.database.base import Base
from app.database.seed import seed_catalog
from app.database.session import SessionLocal, engine
from app import models  # noqa: F401 - register models before create_all
from app.services.ai.provider import llm_adapter
from app.services.rag.embeddings import active_embedding_backend

_init_lock = threading.Lock()
_initialized = False


def _ensure_db_initialized() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_catalog(db)
        finally:
            db.close()
        _initialized = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_db_initialized()
    yield


app = FastAPI(
    title="LearnPath AI API",
    description=(
        "Personalized AI Learning Assistant backend: adaptive diagnostics, explainable "
        "performance analytics, hybrid recommendations, live educational resource discovery, "
        "document-grounded RAG AI tutor, adaptive quizzes, learning paths, and spaced repetition."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    _ensure_db_initialized()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred. Please retry or check server logs."},
    )


@app.get("/api/health", tags=["health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "database": "sqlite" if settings.is_sqlite else "postgresql",
        "cache": cache.backend_name,
        "llm_provider": llm_adapter.configured_provider,
        "llm_available": llm_adapter.is_available,
        "embedding_backend": active_embedding_backend(),
        "search_provider": settings.SEARCH_PROVIDER,
    }


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(subjects.router)
app.include_router(performance.router)
app.include_router(resources.router)
app.include_router(documents.router)
app.include_router(tutor.router)
app.include_router(quizzes.router)
app.include_router(learning_paths.router)
app.include_router(admin.router)

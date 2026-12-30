"""Admin and educator management routes with strict student privacy boundaries.

Administrators CANNOT access private student tutor conversations or uploaded files.
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.cache import cache
from app.core.config import settings
from app.core.ssrf import normalize_url, validate_external_url
from app.database.session import get_db
from app.models.curriculum import Course, IngestionLog, LearningMaterial, Subject, Topic
from app.models.learning import Assessment, LearningPath
from app.models.user import User
from app.schemas.learning import ResourceCreateAdmin
from app.services.ai.provider import llm_adapter
from app.services.rag.embeddings import active_embedding_backend

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_roles("admin", "educator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return {
        "usage": {
            "total_users": db.query(User).count(),
            "students_count": db.query(User).filter(User.role == "student").count(),
            "educators_count": db.query(User).filter(User.role == "educator").count(),
            "subjects_count": db.query(Subject).count(),
            "courses_count": db.query(Course).count(),
            "topics_count": db.query(Topic).count(),
            "resources_count": db.query(LearningMaterial).count(),
            "assessments_submitted": db.query(Assessment).filter(Assessment.status == "submitted").count(),
            "learning_paths_count": db.query(LearningPath).count(),
            "ingestion_errors_count": db.query(IngestionLog).filter(IngestionLog.status != "ok").count(),
        },
        "health": {
            "database": "sqlite" if settings.is_sqlite else "postgresql",
            "cache": cache.backend_name,
            "llm_provider": llm_adapter.configured_provider,
            "embedding_backend": active_embedding_backend(),
            "search_provider": settings.SEARCH_PROVIDER,
        },
        "privacy_notice": (
            "By design, this panel exposes aggregate metrics and catalog controls only. "
            "Private student tutor conversations and uploaded study files are excluded."
        ),
    }


@router.get("/users")
def admin_users(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    users = db.query(User).order_by(User.created_at.desc()).limit(200).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.patch("/users/{user_id}/toggle-active")
def admin_toggle_user(
    user_id: int,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own admin account.")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    target.is_active = not target.is_active
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


@router.post("/resources", status_code=201)
def admin_add_resource(
    payload: ResourceCreateAdmin,
    _admin: User = Depends(require_roles("admin", "educator")),
    db: Session = Depends(get_db),
):
    ok, reason = validate_external_url(payload.source_url, resolve_dns=False)
    if not ok:
        raise HTTPException(status_code=400, detail=f"Invalid resource URL: {reason}")
    norm = normalize_url(payload.source_url)
    existing = db.query(LearningMaterial).filter(LearningMaterial.normalized_url == norm).first()
    if existing:
        raise HTTPException(status_code=409, detail="This resource URL is already registered.")
    mat = LearningMaterial(
        topic_id=payload.topic_id,
        subject_id=payload.subject_id,
        title=payload.title.strip(),
        description=payload.description,
        resource_type=payload.resource_type,
        source_url=payload.source_url.strip(),
        normalized_url=norm,
        source_name=payload.source_name.strip(),
        difficulty=payload.difficulty,
        language=payload.language,
        estimated_minutes=payload.estimated_minutes,
        is_free=payload.is_free,
        verification_status="curated_catalog",
        is_approved=True,
        quality_score=0.92,
    )
    db.add(mat)
    db.commit()
    db.refresh(mat)
    return {"id": mat.id, "title": mat.title, "source_url": mat.source_url}


@router.delete("/resources/{material_id}")
def admin_delete_resource(
    material_id: int,
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    mat = db.query(LearningMaterial).filter(LearningMaterial.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Resource not found.")
    db.delete(mat)
    db.commit()
    return {"deleted": True}


@router.get("/ingestion-logs")
def admin_ingestion_logs(
    _admin: User = Depends(require_roles("admin", "educator")),
    db: Session = Depends(get_db),
):
    logs = db.query(IngestionLog).order_by(IngestionLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "source_url": l.source_url,
            "source_name": l.source_name,
            "status": l.status,
            "error_message": l.error_message,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]

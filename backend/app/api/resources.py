"""Educational resource discovery, filtering, and bookmark routes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.curriculum import LearningMaterial
from app.models.user import SavedResource, User
from app.schemas.learning import ResourceOut, ResourceSaveRequest, ResourceSearchRequest
from app.services.resource_discovery.discovery import discover_and_store_resources

router = APIRouter(prefix="/api/resources", tags=["resources"])


def _mat_to_out(
    m: LearningMaterial,
    saved_ids: set[int],
    rank_score: Optional[float] = None,
    rank_reason: Optional[str] = None,
) -> ResourceOut:
    return ResourceOut(
        id=m.id,
        topic_id=m.topic_id,
        subject_id=m.subject_id,
        title=m.title,
        description=m.description,
        resource_type=m.resource_type,
        source_url=m.source_url,
        source_name=m.source_name,
        author=m.author,
        difficulty=m.difficulty,
        language=m.language,
        estimated_minutes=m.estimated_minutes,
        is_free=m.is_free,
        publication_date=m.publication_date,
        verification_status=m.verification_status,
        quality_score=m.quality_score,
        content_snippet=m.content_snippet,
        retrieved_at=m.retrieved_at,
        is_saved=(m.id in saved_ids),
        rank_score=rank_score,
        rank_reason=rank_reason,
    )


@router.post("/search")
def search_resources(
    payload: ResourceSearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    outcome = discover_and_store_resources(
        db=db,
        query=payload.query,
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        resource_type=payload.resource_type,
        difficulty=payload.difficulty,
        language=payload.language,
        max_results=payload.max_results,
        include_live_web=payload.include_live_web,
    )
    saved_ids = {
        s.material_id for s in db.query(SavedResource).filter(SavedResource.user_id == user.id).all()
    }
    items = [
        _mat_to_out(entry["material"], saved_ids, entry["rank_score"], entry["rank_reason"]).model_dump(mode="json")
        for entry in outcome["results"]
    ]
    return {
        "items": items,
        "total": len(items),
        "sources_queried": outcome["sources_queried"],
        "live_discovered_count": outcome["live_discovered_count"],
        "search_provider": outcome["search_provider"],
        "verification_note": (
            "Resources marked 'verified' were returned live from official public APIs; "
            "'curated_catalog' links point to official documentation portals; "
            "'metadata_only' items were indexed by API metadata without full page scraping."
        ),
    }


@router.get("", response_model=List[ResourceOut])
def list_resources(
    q: Optional[str] = Query(default=None),
    subject_id: Optional[int] = Query(default=None),
    topic_id: Optional[int] = Query(default=None),
    resource_type: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    free_only: bool = Query(default=False),
    saved_only: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved_ids = {
        s.material_id for s in db.query(SavedResource).filter(SavedResource.user_id == user.id).all()
    }
    query = db.query(LearningMaterial).filter(LearningMaterial.is_approved.is_(True))
    if subject_id:
        query = query.filter(LearningMaterial.subject_id == subject_id)
    if topic_id:
        query = query.filter(LearningMaterial.topic_id == topic_id)
    if resource_type:
        query = query.filter(LearningMaterial.resource_type == resource_type)
    if difficulty:
        query = query.filter(LearningMaterial.difficulty == difficulty)
    if free_only:
        query = query.filter(LearningMaterial.is_free.is_(True))
    if saved_only:
        if not saved_ids:
            return []
        query = query.filter(LearningMaterial.id.in_(saved_ids))
    mats = query.order_by(LearningMaterial.quality_score.desc(), LearningMaterial.retrieved_at.desc()).limit(100).all()
    if q:
        ql = q.lower().strip()
        mats = [
            m for m in mats
            if ql in f"{m.title} {m.description} {m.source_name}".lower()
        ]
    return [_mat_to_out(m, saved_ids) for m in mats]


@router.post("/save")
def save_resource(
    payload: ResourceSaveRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mat = db.query(LearningMaterial).filter(LearningMaterial.id == payload.material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Learning resource not found.")
    existing = db.query(SavedResource).filter(
        SavedResource.user_id == user.id, SavedResource.material_id == mat.id
    ).first()
    if not existing:
        db.add(SavedResource(user_id=user.id, material_id=mat.id))
        db.commit()
    return {"saved": True, "material_id": mat.id}


@router.delete("/save/{material_id}")
def unsave_resource(
    material_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(SavedResource).filter(
        SavedResource.user_id == user.id, SavedResource.material_id == material_id
    ).delete()
    db.commit()
    return {"saved": False, "material_id": material_id}


@router.get("/{material_id}", response_model=ResourceOut)
def get_resource(material_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mat = db.query(LearningMaterial).filter(LearningMaterial.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Learning resource not found.")
    saved_ids = {
        s.material_id for s in db.query(SavedResource).filter(SavedResource.user_id == user.id).all()
    }
    return _mat_to_out(mat, saved_ids)

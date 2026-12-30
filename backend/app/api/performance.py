"""Performance analytics and recommendations routes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.curriculum import LearningMaterial
from app.models.learning import Recommendation
from app.models.user import User
from app.schemas.learning import RecommendationOut
from app.services.performance.analyzer import compute_performance_overview
from app.services.recommendations.engine import RECOMMENDATION_WEIGHTS, generate_recommendations

router = APIRouter(prefix="/api", tags=["performance"])


@router.get("/performance/overview")
def performance_overview(
    subject_id: Optional[int] = Query(default=None),
    course_id: Optional[int] = Query(default=None),
    days: Optional[int] = Query(default=None, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return compute_performance_overview(db, user.id, subject_id=subject_id, course_id=course_id, days=days)


@router.get("/performance/subjects")
def performance_subjects(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    data = compute_performance_overview(db, user.id)
    return data["subject_breakdown"]


@router.get("/performance/topics")
def performance_topics(
    subject_id: Optional[int] = Query(default=None),
    course_id: Optional[int] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    data = compute_performance_overview(db, user.id, subject_id=subject_id, course_id=course_id)
    return data["topic_mastery"]


@router.get("/performance/history")
def performance_history(
    days: Optional[int] = Query(default=None, ge=1, le=365),
    subject_id: Optional[int] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    data = compute_performance_overview(db, user.id, subject_id=subject_id, days=days)
    return data["history"]


def _rec_to_out(db: Session, r: Recommendation) -> RecommendationOut:
    mat = db.query(LearningMaterial).filter(LearningMaterial.id == r.material_id).first() if r.material_id else None
    return RecommendationOut(
        id=r.id,
        topic_id=r.topic_id,
        material_id=r.material_id,
        title=r.title,
        subject_name=r.subject_name,
        difficulty=r.difficulty,
        estimated_minutes=r.estimated_minutes,
        score=r.score,
        score_breakdown=r.score_breakdown or {},
        reason=r.reason,
        status=r.status,
        material_url=mat.source_url if mat else None,
        material_type=mat.resource_type if mat else None,
    )


@router.get("/recommendations", response_model=List[RecommendationOut])
def get_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.user_id == user.id, Recommendation.status == "active")
        .order_by(Recommendation.score.desc())
        .all()
    )
    if not recs:
        recs = generate_recommendations(db, user.id, limit=8)
    return [_rec_to_out(db, r) for r in recs]


@router.post("/recommendations/generate", response_model=List[RecommendationOut])
def regenerate_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recs = generate_recommendations(db, user.id, limit=8)
    return [_rec_to_out(db, r) for r in recs]


@router.get("/recommendations/explanations")
def recommendation_explanations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.user_id == user.id, Recommendation.status == "active")
        .order_by(Recommendation.score.desc())
        .all()
    )
    return {
        "weights": RECOMMENDATION_WEIGHTS,
        "heuristic_note": (
            "Weights are starting heuristics combining knowledge gaps, prerequisite importance, "
            "learning goal relevance, difficulty fit, and preferred format/language."
        ),
        "items": [
            {
                "recommendation_id": r.id,
                "title": r.title,
                "score": r.score,
                "breakdown": r.score_breakdown,
                "reason": r.reason,
            }
            for r in recs
        ],
    }

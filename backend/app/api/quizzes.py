"""Adaptive quizzes, diagnostics, submission grading, and result review routes."""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.curriculum import Topic
from app.models.learning import Assessment, AssessmentResponse, Question
from app.models.user import User
from app.schemas.learning import (
    QuestionPublicOut,
    QuestionResultOut,
    QuizGenerateRequest,
    QuizOut,
    QuizSubmitRequest,
)
from app.services.quiz.engine import generate_quiz, submit_quiz
from app.services.recommendations.engine import generate_recommendations

router = APIRouter(prefix="/api/quizzes", tags=["quizzes"])


def _topic_titles(db: Session, questions: List[Question]) -> Dict[int, str]:
    tids = {q.topic_id for q in questions if q.topic_id is not None}
    if not tids:
        return {}
    return {t.id: t.title for t in db.query(Topic).filter(Topic.id.in_(tids)).all()}


def _quiz_to_out(db: Session, a: Assessment, include_questions: bool = True) -> QuizOut:
    tmap = _topic_titles(db, a.questions) if include_questions else {}
    qs = [
        QuestionPublicOut(
            id=q.id,
            topic_id=q.topic_id,
            topic_title=tmap.get(q.topic_id, "") if q.topic_id else "",
            order_index=q.order_index,
            question_type=q.question_type,
            question_text=q.question_text,
            options=q.options,
            learning_objective=q.learning_objective,
            difficulty=q.difficulty,
            flagged_for_review=q.flagged_for_review,
        )
        for q in a.questions
    ] if include_questions else []
    return QuizOut(
        id=a.id,
        course_id=a.course_id,
        topic_id=a.topic_id,
        title=a.title,
        assessment_type=a.assessment_type,
        difficulty=a.difficulty,
        total_questions=a.total_questions,
        time_limit_minutes=a.time_limit_minutes,
        status=a.status,
        score_percent=a.score_percent,
        correct_count=a.correct_count,
        feedback_summary=a.feedback_summary,
        started_at=a.started_at,
        submitted_at=a.submitted_at,
        questions=qs,
    )


@router.post("/generate", response_model=QuizOut, status_code=201)
def create_quiz(
    payload: QuizGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = generate_quiz(
        db=db,
        user_id=user.id,
        course_id=payload.course_id,
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        topic_ids=payload.topic_ids or None,
        difficulty=payload.difficulty,
        question_count=payload.question_count,
        assessment_type=payload.assessment_type,
        question_types=payload.question_types or None,
        time_limit_minutes=payload.time_limit_minutes,
        document_id=payload.document_id,
    )
    return _quiz_to_out(db, a, include_questions=True)


@router.get("", response_model=List[QuizOut])
def list_quizzes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(Assessment)
        .filter(Assessment.user_id == user.id)
        .order_by(Assessment.created_at.desc())
        .all()
    )
    return [_quiz_to_out(db, a, include_questions=False) for a in items]


@router.get("/{quiz_id}", response_model=QuizOut)
def get_quiz(quiz_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Assessment).filter(Assessment.id == quiz_id, Assessment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    # Never reveal correct answers or explanations on this pre-submission endpoint.
    return _quiz_to_out(db, a, include_questions=True)


@router.post("/{quiz_id}/submit")
def submit_quiz_route(
    quiz_id: int,
    payload: QuizSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    a = db.query(Assessment).filter(Assessment.id == quiz_id, Assessment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    updated = submit_quiz(db, user.id, a, [ans.model_dump() for ans in payload.answers])
    # Refresh personalized recommendations after new assessment evidence
    generate_recommendations(db, user.id, limit=8)
    return get_quiz_results(updated.id, user, db)


@router.get("/{quiz_id}/results")
def get_quiz_results(
    quiz_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    a = db.query(Assessment).filter(Assessment.id == quiz_id, Assessment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    if a.status != "submitted":
        raise HTTPException(status_code=400, detail="Quiz must be submitted before viewing answers and explanations.")

    tmap = _topic_titles(db, a.questions)
    resps = {
        r.question_id: r
        for r in db.query(AssessmentResponse)
        .filter(AssessmentResponse.assessment_id == a.id, AssessmentResponse.user_id == user.id)
        .all()
    }
    results: List[Dict[str, Any]] = []
    for q in a.questions:
        r = resps.get(q.id)
        results.append(
            QuestionResultOut(
                id=q.id,
                topic_id=q.topic_id,
                topic_title=tmap.get(q.topic_id, "") if q.topic_id else "",
                order_index=q.order_index,
                question_type=q.question_type,
                question_text=q.question_text,
                options=q.options,
                learning_objective=q.learning_objective,
                difficulty=q.difficulty,
                flagged_for_review=q.flagged_for_review,
                correct_answer=q.correct_answer,
                explanation=q.explanation,
                source_reference=q.source_reference,
                user_answer=r.answer if r else "",
                is_correct=r.is_correct if r else False,
                score=r.score if r else 0.0,
                feedback=r.feedback if r else "",
                needs_manual_review=r.needs_manual_review if r else False,
            ).model_dump(mode="json")
        )
    return {
        "id": a.id,
        "title": a.title,
        "assessment_type": a.assessment_type,
        "difficulty": a.difficulty,
        "status": a.status,
        "total_questions": a.total_questions,
        "correct_count": a.correct_count or 0,
        "score_percent": a.score_percent or 0.0,
        "feedback_summary": a.feedback_summary,
        "submitted_at": a.submitted_at.isoformat() if a.submitted_at else None,
        "questions": results,
    }

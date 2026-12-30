"""Learning paths, study tasks, planner, and spaced-repetition revision routes."""

from __future__ import annotations

from datetime import timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import ensure_utc, utcnow
from app.database.session import get_db
from app.models.curriculum import Subject, Topic
from app.models.learning import LearningPath, LearningTask, RevisionSchedule
from app.models.user import User
from app.schemas.learning import (
    LearningPathGenerateRequest,
    LearningPathOut,
    LearningPathUpdateRequest,
    RevisionCompleteRequest,
    RevisionOut,
    RevisionScheduleRequest,
    TaskCreateRequest,
    TaskOut,
    TaskUpdateRequest,
)
from app.services.learning_path.generator import generate_learning_path
from app.services.notifications.service import record_study_activity
from app.services.revision.scheduler import apply_sm2_review

router = APIRouter(prefix="/api", tags=["learning-path"])


def _task_to_out(db: Session, t: LearningTask) -> TaskOut:
    topic_title = ""
    if t.topic_id:
        tp = db.query(Topic.title).filter(Topic.id == t.topic_id).first()
        topic_title = tp[0] if tp else ""
    return TaskOut(
        id=t.id,
        learning_path_id=t.learning_path_id,
        topic_id=t.topic_id,
        topic_title=topic_title,
        title=t.title,
        description=t.description,
        task_type=t.task_type,
        stage_title=t.stage_title,
        estimated_minutes=t.estimated_minutes,
        priority=t.priority,
        scheduled_at=t.scheduled_at,
        completed_at=t.completed_at,
        status=t.status,
        notes=t.notes or "",
    )


def _path_to_out(db: Session, lp: LearningPath) -> LearningPathOut:
    tasks = (
        db.query(LearningTask)
        .filter(LearningTask.learning_path_id == lp.id)
        .order_by(LearningTask.scheduled_at.asc(), LearningTask.id.asc())
        .all()
    )
    completed = sum(1 for t in tasks if t.status == "completed")
    pct = round((completed / len(tasks)) * 100.0, 1) if tasks else 0.0
    return LearningPathOut(
        id=lp.id,
        course_id=lp.course_id,
        title=lp.title,
        goal=lp.goal,
        target_completion_date=lp.target_completion_date,
        weekly_hours=lp.weekly_hours,
        roadmap_data=lp.roadmap_data or {},
        status=lp.status,
        progress_percent=pct,
        created_at=lp.created_at,
        updated_at=lp.updated_at,
        tasks=[_task_to_out(db, t) for t in tasks],
    )


@router.post("/learning-paths/generate", response_model=LearningPathOut, status_code=201)
def create_learning_path(
    payload: LearningPathGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lp = generate_learning_path(
        db=db,
        user_id=user.id,
        goal=payload.goal,
        course_id=payload.course_id,
        subject_id=payload.subject_id,
        title=payload.title,
        weekly_hours=payload.weekly_hours,
        target_completion_date=payload.target_completion_date,
    )
    return _path_to_out(db, lp)


@router.get("/learning-paths", response_model=List[LearningPathOut])
def list_learning_paths(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    paths = (
        db.query(LearningPath)
        .filter(LearningPath.user_id == user.id)
        .order_by(LearningPath.created_at.desc())
        .all()
    )
    return [_path_to_out(db, lp) for lp in paths]


@router.get("/learning-paths/{path_id}", response_model=LearningPathOut)
def get_learning_path(path_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lp = db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user.id).first()
    if not lp:
        raise HTTPException(status_code=404, detail="Learning path not found.")
    return _path_to_out(db, lp)


@router.patch("/learning-paths/{path_id}", response_model=LearningPathOut)
def update_learning_path(
    path_id: int,
    payload: LearningPathUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lp = db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user.id).first()
    if not lp:
        raise HTTPException(status_code=404, detail="Learning path not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(lp, k, v)
    db.commit()
    db.refresh(lp)
    return _path_to_out(db, lp)


@router.delete("/learning-paths/{path_id}")
def delete_learning_path(path_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lp = db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user.id).first()
    if not lp:
        raise HTTPException(status_code=404, detail="Learning path not found.")
    db.delete(lp)
    db.commit()
    return {"deleted": True}


# --- Study Tasks / Schedule ---

@router.get("/learning-tasks", response_model=List[TaskOut])
def list_learning_tasks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tasks = (
        db.query(LearningTask)
        .filter(LearningTask.user_id == user.id)
        .order_by(LearningTask.scheduled_at.asc(), LearningTask.priority.asc())
        .all()
    )
    return [_task_to_out(db, t) for t in tasks]


@router.post("/learning-tasks", response_model=TaskOut, status_code=201)
def create_learning_task(
    payload: TaskCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = LearningTask(
        user_id=user.id,
        learning_path_id=payload.learning_path_id,
        topic_id=payload.topic_id,
        title=payload.title.strip(),
        description=payload.description,
        task_type=payload.task_type,
        estimated_minutes=payload.estimated_minutes,
        priority=payload.priority,
        scheduled_at=payload.scheduled_at or utcnow() + timedelta(hours=2),
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_to_out(db, task)


@router.patch("/learning-tasks/{task_id}", response_model=TaskOut)
def update_learning_task(
    task_id: int,
    payload: TaskUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(LearningTask).filter(LearningTask.id == task_id, LearningTask.user_id == user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Learning task not found.")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(task, k, v)
    if data.get("status") == "completed" and task.completed_at is None:
        task.completed_at = utcnow()
        record_study_activity(db, user.id)
    db.commit()
    db.refresh(task)
    return _task_to_out(db, task)


@router.post("/learning-tasks/{task_id}/complete", response_model=TaskOut)
def complete_learning_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(LearningTask).filter(LearningTask.id == task_id, LearningTask.user_id == user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Learning task not found.")
    task.status = "completed"
    task.completed_at = utcnow()
    record_study_activity(db, user.id)
    db.commit()
    db.refresh(task)
    return _task_to_out(db, task)


@router.delete("/learning-tasks/{task_id}")
def delete_learning_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(LearningTask).filter(LearningTask.id == task_id, LearningTask.user_id == user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Learning task not found.")
    db.delete(task)
    db.commit()
    return {"deleted": True}


# --- Spaced Repetition Revision ---

def _rev_to_out(db: Session, rev: RevisionSchedule) -> RevisionOut:
    topic = db.query(Topic).filter(Topic.id == rev.topic_id).first()
    subj_name = ""
    if topic:
        from app.models.curriculum import Course
        course = db.query(Course).filter(Course.id == topic.course_id).first()
        if course:
            subj = db.query(Subject).filter(Subject.id == course.subject_id).first()
            subj_name = subj.name if subj else ""
    now = utcnow()
    due_dt = ensure_utc(rev.next_review_at) or now
    is_due = due_dt <= now and rev.status != "completed"
    return RevisionOut(
        id=rev.id,
        topic_id=rev.topic_id,
        topic_title=topic.title if topic else f"Topic #{rev.topic_id}",
        subject_name=subj_name,
        next_review_at=due_dt,
        repetition_count=rev.repetition_count,
        review_interval_days=rev.review_interval_days,
        ease_factor=rev.ease_factor,
        last_result=rev.last_result,
        flashcard_front=rev.flashcard_front,
        flashcard_back=rev.flashcard_back,
        missed_question_hint=rev.missed_question_hint,
        status="due" if is_due else rev.status,
        is_due=is_due,
    )


@router.get("/revision/due", response_model=List[RevisionOut])
def list_revisions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    revs = (
        db.query(RevisionSchedule)
        .filter(RevisionSchedule.user_id == user.id)
        .order_by(RevisionSchedule.next_review_at.asc())
        .all()
    )
    return [_rev_to_out(db, r) for r in revs]


@router.post("/revision/schedule", response_model=RevisionOut, status_code=201)
def schedule_revision(
    payload: RevisionScheduleRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.query(Topic).filter(Topic.id == payload.topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found.")
    rev = (
        db.query(RevisionSchedule)
        .filter(RevisionSchedule.user_id == user.id, RevisionSchedule.topic_id == topic.id)
        .first()
    )
    when = payload.next_review_at or utcnow()
    if rev is None:
        rev = RevisionSchedule(
            user_id=user.id,
            topic_id=topic.id,
            next_review_at=when,
            repetition_count=0,
            review_interval_days=1,
            ease_factor=2.5,
            flashcard_front=payload.flashcard_front or f"What are the core ideas behind {topic.title}?",
            flashcard_back=payload.flashcard_back or topic.summary_notes or topic.description,
            status="due" if ensure_utc(when) <= utcnow() else "upcoming",
        )
        db.add(rev)
    else:
        rev.next_review_at = when
        if payload.flashcard_front:
            rev.flashcard_front = payload.flashcard_front
        if payload.flashcard_back:
            rev.flashcard_back = payload.flashcard_back
        rev.status = "due" if ensure_utc(when) <= utcnow() else "upcoming"
    db.commit()
    db.refresh(rev)
    return _rev_to_out(db, rev)


@router.post("/revision/complete", response_model=RevisionOut)
def complete_revision(
    payload: RevisionCompleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rev = (
        db.query(RevisionSchedule)
        .filter(RevisionSchedule.id == payload.revision_id, RevisionSchedule.user_id == user.id)
        .first()
    )
    if not rev:
        raise HTTPException(status_code=404, detail="Revision item not found.")
    apply_sm2_review(rev, payload.quality)
    record_study_activity(db, user.id)
    db.commit()
    db.refresh(rev)
    return _rev_to_out(db, rev)

"""Student profile, onboarding, study notes, and notifications routes."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import Notification, StudentProfile, StudyNote, User
from app.schemas.auth import (
    NotificationOut,
    OnboardingCompleteRequest,
    ProfileOut,
    ProfileUpdateRequest,
    StudyNoteCreate,
    StudyNoteOut,
    StudyNoteUpdate,
)
from app.services.recommendations.engine import generate_recommendations

router = APIRouter(prefix="/api", tags=["profile"])


def _ensure_profile(db: Session, user: User) -> StudentProfile:
    prof = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    if not prof:
        prof = StudentProfile(user_id=user.id)
        db.add(prof)
        db.commit()
        db.refresh(prof)
    return prof


def _profile_to_out(prof: StudentProfile, user: User) -> ProfileOut:
    return ProfileOut(
        id=prof.id,
        user_id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        education_level=prof.education_level,
        course=prof.course,
        semester=prof.semester,
        institution=prof.institution,
        preferred_language=prof.preferred_language,
        subjects_of_interest=prof.subjects_of_interest or [],
        learning_goals=prof.learning_goals or [],
        daily_study_minutes=prof.daily_study_minutes,
        weekly_availability_hours=prof.weekly_availability_hours,
        weekly_availability=prof.weekly_availability or {},
        target_completion_date=prof.target_completion_date,
        preferred_formats=prof.preferred_formats or [],
        difficulty_preference=prof.difficulty_preference,
        onboarding_completed=prof.onboarding_completed,
        study_streak_days=prof.study_streak_days,
        last_study_date=prof.last_study_date,
        updated_at=prof.updated_at,
    )


def _apply_profile_updates(prof: StudentProfile, user: User, payload: ProfileUpdateRequest) -> None:
    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"]:
        user.name = data.pop("name").strip()
    else:
        data.pop("name", None)
    for field, val in data.items():
        if hasattr(prof, field):
            setattr(prof, field, val)


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _profile_to_out(_ensure_profile(db, user), user)


@router.patch("/profile", response_model=ProfileOut)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = _ensure_profile(db, user)
    _apply_profile_updates(prof, user, payload)
    db.commit()
    db.refresh(prof)
    db.refresh(user)
    return _profile_to_out(prof, user)


@router.post("/onboarding/complete", response_model=ProfileOut)
def complete_onboarding(
    payload: OnboardingCompleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = _ensure_profile(db, user)
    _apply_profile_updates(prof, user, payload)
    prof.onboarding_completed = True
    db.commit()
    db.refresh(prof)
    db.refresh(user)
    # Seed initial personalized recommendations from onboarding preferences
    generate_recommendations(db, user.id, limit=8)
    return _profile_to_out(prof, user)


# --- Notifications ---

@router.get("/notifications", response_model=List[NotificationOut])
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).update(
        {"is_read": True}
    )
    db.commit()
    return {"ok": True}


# --- Personal Study Notes ---

@router.get("/notes", response_model=List[StudyNoteOut])
def list_notes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(StudyNote)
        .filter(StudyNote.user_id == user.id)
        .order_by(StudyNote.updated_at.desc())
        .all()
    )


@router.post("/notes", response_model=StudyNoteOut, status_code=201)
def create_note(payload: StudyNoteCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = StudyNote(user_id=user.id, **payload.model_dump())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.patch("/notes/{note_id}", response_model=StudyNoteOut)
def update_note(
    note_id: int,
    payload: StudyNoteUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(note, k, v)
    db.commit()
    db.refresh(note)
    return note


@router.delete("/notes/{note_id}")
def delete_note(note_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")
    db.delete(note)
    db.commit()
    return {"ok": True}

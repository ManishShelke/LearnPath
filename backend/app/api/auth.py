"""Authentication, session, password reset, account export & deletion API routes."""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    create_access_token,
    ensure_utc,
    generate_reset_token,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.database.session import get_db
from app.models.learning import Assessment, LearningPath, LearningTask, RevisionSchedule, TopicMastery
from app.models.tutor import TutorConversation, UploadedDocument
from app.models.user import Notification, PasswordResetToken, SavedResource, StudentProfile, StudyNote, User
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
)
from app.services.notifications.service import create_notification

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    enforce_rate_limit(request, scope="auth", limit=settings.AUTH_RATE_LIMIT_PER_MINUTE)
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    # Never allow self-registration as admin
    role = "educator" if payload.role == "educator" else "student"
    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = StudentProfile(
        user_id=user.id,
        preferred_language="English",
        subjects_of_interest=[],
        learning_goals=[],
        preferred_formats=["documentation", "article", "video"],
        onboarding_completed=False,
    )
    db.add(profile)
    create_notification(
        db,
        user_id=user.id,
        title="Welcome to LearnPath AI",
        message="Complete your quick onboarding preferences, then take a short diagnostic assessment to map your starting mastery.",
        category="milestone",
        link_url="/onboarding",
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role, user.email)
    _set_auth_cookie(response, token)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user), onboarding_completed=False)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    enforce_rate_limit(request, scope="auth", limit=settings.AUTH_RATE_LIMIT_PER_MINUTE)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    token = create_access_token(user.id, user.role, user.email)
    _set_auth_cookie(response, token)
    return AuthResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        onboarding_completed=bool(profile.onboarding_completed) if profile else False,
    )


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key=settings.COOKIE_NAME, path="/")
    return {"message": "Signed out successfully."}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    return {
        "user": UserOut.model_validate(user).model_dump(),
        "onboarding_completed": bool(profile.onboarding_completed) if profile else False,
        "study_streak_days": profile.study_streak_days if profile else 0,
    }


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, scope="auth", limit=settings.AUTH_RATE_LIMIT_PER_MINUTE)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    res: Dict[str, Any] = {
        "message": "If an account exists for that email, a password reset link has been prepared."
    }
    if user:
        raw, digest = generate_reset_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=digest,
                expires_at=utcnow() + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES),
            )
        )
        db.commit()
        # Only expose raw reset token in non-production environments (no SMTP server bundled locally)
        if settings.APP_ENV.lower() != "production":
            res["dev_reset_token"] = raw
    return res


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, scope="auth", limit=settings.AUTH_RATE_LIMIT_PER_MINUTE)
    digest = hash_token(payload.token)
    row = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == digest).first()
    if not row or row.used_at is not None:
        raise HTTPException(status_code=400, detail="Invalid or already-used reset token.")
    exp = ensure_utc(row.expires_at)
    if exp and exp < utcnow():
        raise HTTPException(status_code=400, detail="Reset token has expired. Please request a new one.")

    user = db.query(User).filter(User.id == row.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    user.password_hash = hash_password(payload.new_password)
    row.used_at = utcnow()
    db.commit()
    return {"message": "Password updated successfully. You can now sign in."}


@router.get("/export")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Export the authenticated student's own data (GDPR-style portability)."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    docs = db.query(UploadedDocument).filter(UploadedDocument.user_id == user.id).all()
    assessments = db.query(Assessment).filter(Assessment.user_id == user.id).all()
    mastery = db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()
    paths = db.query(LearningPath).filter(LearningPath.user_id == user.id).all()
    tasks = db.query(LearningTask).filter(LearningTask.user_id == user.id).all()
    convs = db.query(TutorConversation).filter(TutorConversation.user_id == user.id).all()
    notes = db.query(StudyNote).filter(StudyNote.user_id == user.id).all()
    saved = db.query(SavedResource).filter(SavedResource.user_id == user.id).all()
    revs = db.query(RevisionSchedule).filter(RevisionSchedule.user_id == user.id).all()
    notifs = db.query(Notification).filter(Notification.user_id == user.id).all()

    return {
        "exported_at": utcnow().isoformat(),
        "user": UserOut.model_validate(user).model_dump(mode="json"),
        "profile": {
            "education_level": profile.education_level if profile else None,
            "course": profile.course if profile else None,
            "semester": profile.semester if profile else None,
            "institution": profile.institution if profile else None,
            "preferred_language": profile.preferred_language if profile else "English",
            "subjects_of_interest": profile.subjects_of_interest if profile else [],
            "learning_goals": profile.learning_goals if profile else [],
            "daily_study_minutes": profile.daily_study_minutes if profile else 60,
            "weekly_availability_hours": profile.weekly_availability_hours if profile else 7.0,
        },
        "assessments": [
            {"id": a.id, "title": a.title, "type": a.assessment_type, "score_percent": a.score_percent, "status": a.status}
            for a in assessments
        ],
        "topic_mastery": [
            {"topic_id": m.topic_id, "score": m.mastery_score, "confidence": m.confidence_level, "evidence_count": m.evidence_count}
            for m in mastery
        ],
        "learning_paths": [{"id": p.id, "title": p.title, "goal": p.goal, "status": p.status} for p in paths],
        "learning_tasks": [{"id": t.id, "title": t.title, "status": t.status} for t in tasks],
        "documents": [{"id": d.id, "filename": d.filename, "doc_kind": d.doc_kind} for d in docs],
        "tutor_conversations": [{"id": c.id, "title": c.title, "message_count": len(c.messages)} for c in convs],
        "study_notes": [{"id": n.id, "title": n.title, "content": n.content} for n in notes],
        "saved_resource_ids": [s.material_id for s in saved],
        "revision_items": [{"topic_id": r.topic_id, "status": r.status, "repetitions": r.repetition_count} for r in revs],
        "notifications_count": len(notifs),
    }


@router.delete("/account")
def delete_my_account(response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete the user's account, uploaded files on disk, and all associated learning records."""
    import os

    docs = db.query(UploadedDocument).filter(UploadedDocument.user_id == user.id).all()
    for d in docs:
        try:
            if d.storage_path and os.path.exists(d.storage_path):
                os.remove(d.storage_path)
        except OSError:
            pass
    db.delete(user)
    db.commit()
    response.delete_cookie(key=settings.COOKIE_NAME, path="/")
    return {"message": "Your account and associated data have been permanently deleted."}

"""Notifications and gentle study-streak helpers."""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models.user import Notification, StudentProfile


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str = "system",
    link_url: Optional[str] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title[:160],
        message=message,
        category=category,
        link_url=link_url,
        is_read=False,
    )
    db.add(notif)
    db.flush()
    return notif


def record_study_activity(db: Session, user_id: int) -> None:
    """Update student's gentle daily study streak when completing a real learning activity."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return
    today = utcnow().date()
    today_str = today.isoformat()
    if profile.last_study_date == today_str:
        return
    yesterday_str = (today - timedelta(days=1)).isoformat()
    if profile.last_study_date == yesterday_str:
        profile.study_streak_days = (profile.study_streak_days or 0) + 1
    else:
        profile.study_streak_days = 1
    profile.last_study_date = today_str
    db.flush()

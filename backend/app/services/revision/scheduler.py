"""Configurable SM-2 style spaced-repetition scheduler."""

from __future__ import annotations

from datetime import timedelta
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models.curriculum import Topic
from app.models.learning import AssessmentResponse, Question, RevisionSchedule


def sync_revision_from_assessment(
    db: Session,
    user_id: int,
    graded_pairs: List[Tuple[Question, AssessmentResponse]],
) -> None:
    """Create or adjust spaced-repetition cards based on actual assessment results."""
    now = utcnow()
    cache_by_topic: dict[int, RevisionSchedule] = {}
    for q, r in graded_pairs:
        if q.topic_id is None or r.needs_manual_review:
            continue
        topic = db.query(Topic).filter(Topic.id == q.topic_id).first()
        if not topic:
            continue
        rev = cache_by_topic.get(q.topic_id)
        if rev is None:
            rev = (
                db.query(RevisionSchedule)
                .filter(RevisionSchedule.user_id == user_id, RevisionSchedule.topic_id == q.topic_id)
                .first()
            )
        is_miss = r.score < 0.75
        if rev is None:
            interval = 1 if is_miss else 3
            rev = RevisionSchedule(
                user_id=user_id,
                topic_id=q.topic_id,
                next_review_at=now + timedelta(hours=12 if is_miss else 24 * interval),
                repetition_count=0 if is_miss else 1,
                review_interval_days=interval,
                ease_factor=2.5,
                last_result="missed" if is_miss else "recalled",
                flashcard_front=f"Key concept in {topic.title}: {q.learning_objective or q.question_text[:180]}",
                flashcard_back=q.explanation or topic.summary_notes[:360] or q.correct_answer,
                missed_question_hint=q.question_text[:280] if is_miss else "",
                status="due" if is_miss else "upcoming",
            )
            db.add(rev)
            cache_by_topic[q.topic_id] = rev
        else:
            cache_by_topic[q.topic_id] = rev
            if is_miss:
                rev.repetition_count = 0
                rev.review_interval_days = 1
                rev.ease_factor = max(1.3, round(rev.ease_factor - 0.2, 2))
                rev.next_review_at = now + timedelta(hours=6)
                rev.last_result = "missed"
                rev.missed_question_hint = q.question_text[:280]
                rev.flashcard_front = f"Review missed concept ({topic.title}): {q.question_text[:180]}"
                rev.flashcard_back = q.explanation or q.correct_answer
                rev.status = "due"
            else:
                rev.repetition_count += 1
                if rev.repetition_count == 1:
                    rev.review_interval_days = 2
                elif rev.repetition_count == 2:
                    rev.review_interval_days = 6
                else:
                    rev.review_interval_days = max(1, int(round(rev.review_interval_days * rev.ease_factor)))
                rev.next_review_at = now + timedelta(days=rev.review_interval_days)
                rev.last_result = "recalled"
                rev.status = "upcoming"
    db.flush()


def apply_sm2_review(rev: RevisionSchedule, quality: int) -> RevisionSchedule:
    """Apply configurable SM-2 update from self-rated recall quality (0..5)."""
    now = utcnow()
    q = max(0, min(5, int(quality)))
    if q < 3:
        rev.repetition_count = 0
        rev.review_interval_days = 1
        rev.ease_factor = max(1.3, round(rev.ease_factor - 0.2, 2))
        rev.next_review_at = now + timedelta(days=1)
        rev.last_result = f"needs_retry ({q}/5)"
        rev.status = "due"
    else:
        if rev.repetition_count == 0:
            rev.review_interval_days = 1
        elif rev.repetition_count == 1:
            rev.review_interval_days = 6
        else:
            rev.review_interval_days = max(1, int(round(rev.review_interval_days * rev.ease_factor)))
        rev.repetition_count += 1
        new_ef = rev.ease_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        rev.ease_factor = max(1.3, round(new_ef, 2))
        rev.next_review_at = now + timedelta(days=rev.review_interval_days)
        rev.last_result = f"recalled ({q}/5)"
        rev.status = "upcoming" if q < 5 or rev.repetition_count < 3 else "completed"
    return rev

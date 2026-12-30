"""Explainable student performance analyzer and topic mastery engine.

Scoring rules are transparent and configurable. Estimated diagnostic mastery
is clearly distinguished from confirmed assessment-backed mastery, and opening
a resource or page never increases mastery.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.security import ensure_utc, utcnow
from app.models.curriculum import Course, Subject, Topic
from app.models.learning import (
    Assessment,
    AssessmentResponse,
    LearningTask,
    Question,
    RevisionSchedule,
    TopicMastery,
)

DIFFICULTY_WEIGHTS: Dict[str, float] = {
    "beginner": 1.0,
    "intermediate": 1.25,
    "advanced": 1.5,
}

MASTERY_CONFIG = {
    "recency_alpha": 0.55,          # weight on new evidence vs prior mastery
    "diagnostic_alpha": 0.75,       # initial diagnostic establishes preliminary estimate
    "strong_threshold": 80.0,
    "good_threshold": 65.0,
    "needs_practice_threshold": 45.0,
    "confirmed_min_evidence": 3,
}


def classify_mastery(score: float, evidence_count: int) -> str:
    if evidence_count <= 0:
        return "not_assessed"
    if score >= MASTERY_CONFIG["strong_threshold"]:
        return "strong"
    if score >= MASTERY_CONFIG["good_threshold"]:
        return "good"
    if score >= MASTERY_CONFIG["needs_practice_threshold"]:
        return "needs_practice"
    return "weak"


def update_topic_mastery_from_responses(
    db: Session,
    user_id: int,
    assessment: Assessment,
    responses: List[tuple[Question, AssessmentResponse]],
) -> List[TopicMastery]:
    """Update TopicMastery records from graded quiz/diagnostic responses."""
    grouped: Dict[int, List[tuple[Question, AssessmentResponse]]] = defaultdict(list)
    for q, r in responses:
        if q.topic_id is not None and not r.needs_manual_review:
            grouped[q.topic_id].append((q, r))

    updated: List[TopicMastery] = []
    now = utcnow()
    is_diagnostic = assessment.assessment_type == "diagnostic"
    is_revision = assessment.assessment_type == "revision_quiz"

    for topic_id, items in grouped.items():
        weighted_sum = 0.0
        weight_total = 0.0
        correct = 0
        incorrect = 0

        for q, r in items:
            w = DIFFICULTY_WEIGHTS.get(q.difficulty, 1.0)
            weighted_sum += r.score * 100.0 * w
            weight_total += w
            if r.score >= 0.75:
                correct += 1
            else:
                incorrect += 1

        session_score = (weighted_sum / weight_total) if weight_total > 0 else 0.0
        record = (
            db.query(TopicMastery)
            .filter(TopicMastery.user_id == user_id, TopicMastery.topic_id == topic_id)
            .first()
        )

        if record is None:
            record = TopicMastery(
                user_id=user_id,
                topic_id=topic_id,
                mastery_score=round(session_score, 1),
                evidence_count=len(items),
                correct_count=correct,
                incorrect_count=incorrect,
                repeated_mistake_count=max(0, incorrect - 1),
                confidence_level="diagnostic_estimate" if is_diagnostic else "developing",
                last_assessed_at=now,
            )
            db.add(record)
        else:
            prev = record.mastery_score
            alpha = (
                MASTERY_CONFIG["diagnostic_alpha"]
                if record.evidence_count == 0 and is_diagnostic
                else (0.62 if is_revision else MASTERY_CONFIG["recency_alpha"])
            )
            # Spaced recall bonus for sustained accuracy
            new_score = (1.0 - alpha) * prev + alpha * session_score
            record.mastery_score = round(max(0.0, min(100.0, new_score)), 1)
            record.evidence_count += len(items)
            record.correct_count += correct
            record.incorrect_count += incorrect
            if incorrect > 0 and record.incorrect_count >= 2:
                record.repeated_mistake_count += incorrect
            record.last_assessed_at = now
            if record.evidence_count >= MASTERY_CONFIG["confirmed_min_evidence"] and not (
                is_diagnostic and record.evidence_count < 3
            ):
                record.confidence_level = "confirmed"
            elif is_diagnostic and record.evidence_count < 2:
                record.confidence_level = "diagnostic_estimate"
            else:
                record.confidence_level = "developing"

        record.status_label = classify_mastery(record.mastery_score, record.evidence_count)
        updated.append(record)

    db.flush()
    return updated


def compute_performance_overview(
    db: Session,
    user_id: int,
    subject_id: Optional[int] = None,
    course_id: Optional[int] = None,
    days: Optional[int] = None,
) -> Dict[str, Any]:
    """Compute real, data-backed overview metrics, breakdowns, trends, and factual insights."""
    cutoff = utcnow() - timedelta(days=days) if days else None

    assessments_q = db.query(Assessment).filter(
        Assessment.user_id == user_id, Assessment.status == "submitted"
    )
    if course_id:
        assessments_q = assessments_q.filter(Assessment.course_id == course_id)
    if cutoff:
        assessments_q = assessments_q.filter(Assessment.submitted_at >= cutoff)
    assessments = assessments_q.order_by(Assessment.submitted_at.asc()).all()

    if subject_id:
        valid_course_ids = {
            c.id for c in db.query(Course.id).filter(Course.subject_id == subject_id).all()
        }
        assessments = [a for a in assessments if a.course_id in valid_course_ids]

    scores = [a.score_percent for a in assessments if a.score_percent is not None]
    quiz_average = round(sum(scores) / len(scores), 1) if scores else 0.0

    # Topics and mastery
    topics_q = db.query(Topic, Course, Subject).join(
        Course, Topic.course_id == Course.id
    ).join(Subject, Course.subject_id == Subject.id)
    if subject_id:
        topics_q = topics_q.filter(Subject.id == subject_id)
    if course_id:
        topics_q = topics_q.filter(Course.id == course_id)
    topic_rows = topics_q.all()

    mastery_map = {
        m.topic_id: m
        for m in db.query(TopicMastery).filter(TopicMastery.user_id == user_id).all()
    }

    topic_details: List[Dict[str, Any]] = []
    subject_agg: Dict[int, Dict[str, Any]] = {}

    for topic, course, subject in topic_rows:
        m = mastery_map.get(topic.id)
        score = round(m.mastery_score, 1) if m else None
        status_label = m.status_label if m else "not_assessed"
        confidence = m.confidence_level if m else "unassessed"

        detail = {
            "topic_id": topic.id,
            "topic_title": topic.title,
            "course_id": course.id,
            "course_title": course.title,
            "subject_id": subject.id,
            "subject_name": subject.name,
            "difficulty": topic.difficulty,
            "mastery_score": score,
            "status_label": status_label,
            "confidence_level": confidence,
            "evidence_count": m.evidence_count if m else 0,
            "correct_count": m.correct_count if m else 0,
            "incorrect_count": m.incorrect_count if m else 0,
            "repeated_mistake_count": m.repeated_mistake_count if m else 0,
            "last_assessed_at": ensure_utc(m.last_assessed_at).isoformat() if (m and m.last_assessed_at) else None,
        }
        topic_details.append(detail)

        s_entry = subject_agg.setdefault(
            subject.id,
            {
                "subject_id": subject.id,
                "subject_name": subject.name,
                "scores": [],
                "assessed_topics": 0,
                "total_topics": 0,
                "strong_topics": 0,
                "weak_topics": 0,
            },
        )
        s_entry["total_topics"] += 1
        if m and m.evidence_count > 0:
            s_entry["scores"].append(m.mastery_score)
            s_entry["assessed_topics"] += 1
            if m.status_label in {"strong", "good"}:
                s_entry["strong_topics"] += 1
            elif m.status_label in {"weak", "needs_practice"}:
                s_entry["weak_topics"] += 1

    subject_breakdown = []
    for s in subject_agg.values():
        avg_mastery = round(sum(s["scores"]) / len(s["scores"]), 1) if s["scores"] else 0.0
        subject_breakdown.append(
            {
                "subject_id": s["subject_id"],
                "subject_name": s["subject_name"],
                "average_mastery": avg_mastery,
                "assessed_topics": s["assessed_topics"],
                "total_topics": s["total_topics"],
                "strong_topics": s["strong_topics"],
                "weak_topics": s["weak_topics"],
            }
        )
    subject_breakdown.sort(key=lambda x: (-x["assessed_topics"], x["subject_name"]))

    assessed_topics = [t for t in topic_details if t["evidence_count"] > 0]
    overall_progress = (
        round(sum(t["mastery_score"] or 0.0 for t in assessed_topics) / len(assessed_topics), 1)
        if assessed_topics
        else 0.0
    )

    strongest = sorted(
        [t for t in assessed_topics if (t["mastery_score"] or 0) >= MASTERY_CONFIG["good_threshold"]],
        key=lambda x: -(x["mastery_score"] or 0),
    )[:5]
    weakest = sorted(
        [t for t in assessed_topics if (t["mastery_score"] or 0) < MASTERY_CONFIG["good_threshold"]],
        key=lambda x: (x["mastery_score"] or 0),
    )[:6]
    frequently_missed = sorted(
        [t for t in assessed_topics if t["repeated_mistake_count"] > 0 or t["incorrect_count"] >= 2],
        key=lambda x: (-x["repeated_mistake_count"], -x["incorrect_count"]),
    )[:5]

    # Tasks & completion stats
    tasks = db.query(LearningTask).filter(LearningTask.user_id == user_id).all()
    completed_tasks = sum(1 for t in tasks if t.status == "completed")
    total_tasks = len(tasks)

    # Revision due count
    now = utcnow()
    revs = db.query(RevisionSchedule).filter(RevisionSchedule.user_id == user_id).all()
    due_revisions = sum(
        1 for r in revs if r.next_review_at and ensure_utc(r.next_review_at) <= now and r.status != "completed"
    )

    # Active study days in last 30 days (consistency)
    active_dates = set()
    for a in assessments:
        if a.submitted_at:
            active_dates.add(ensure_utc(a.submitted_at).date().isoformat())
    for t in tasks:
        if t.completed_at:
            active_dates.add(ensure_utc(t.completed_at).date().isoformat())
    recent_30 = {(now - timedelta(days=i)).date().isoformat() for i in range(30)}
    consistency_days = len(active_dates & recent_30)

    # History trend
    history = [
        {
            "assessment_id": a.id,
            "title": a.title,
            "assessment_type": a.assessment_type,
            "difficulty": a.difficulty,
            "score_percent": round(a.score_percent or 0.0, 1),
            "total_questions": a.total_questions,
            "correct_count": a.correct_count or 0,
            "submitted_at": ensure_utc(a.submitted_at).isoformat() if a.submitted_at else None,
        }
        for a in assessments
    ]

    # Insights generated strictly from recorded data
    insights: List[str] = []
    if not assessments:
        insights.append(
            "Complete a short diagnostic assessment or topic quiz so LearnPath AI can establish your baseline mastery and surface real knowledge gaps."
        )
    else:
        if len(scores) >= 2:
            delta = round(scores[-1] - scores[0], 1)
            if delta > 3:
                insights.append(
                    f"Your latest assessment score ({scores[-1]:.1f}%) improved by +{delta} percentage points compared with your earlier recorded attempt ({scores[0]:.1f}%)."
                )
            elif delta < -3:
                insights.append(
                    f"Your latest assessment ({scores[-1]:.1f}%) dipped by {abs(delta):.1f} points from your earliest recorded attempt ({scores[0]:.1f}%). Consider revisiting prerequisite topics."
                )
            else:
                insights.append(
                    f"Your recorded assessment scores have remained steady around {quiz_average:.1f}% across {len(scores)} completed attempts."
                )
        if weakest:
            w = weakest[0]
            label = "preliminary diagnostic estimate" if w["confidence_level"] == "diagnostic_estimate" else "recent assessment evidence"
            insights.append(
                f"Prioritize {w['topic_title']} ({w['subject_name']}): estimated mastery is {w['mastery_score']:.1f}% based on {label}."
            )
        if strongest:
            s0 = strongest[0]
            insights.append(
                f"Strongest recorded concept: {s0['topic_title']} at {s0['mastery_score']:.1f}% mastery ({s0['evidence_count']} graded responses)."
            )
        if due_revisions > 0:
            insights.append(
                f"You have {due_revisions} spaced-repetition revision item(s) due for recall practice."
            )

    return {
        "overall_progress": overall_progress,
        "quiz_average": quiz_average,
        "assessments_completed": len(assessments),
        "assessed_topics_count": len(assessed_topics),
        "total_topics_count": len(topic_details),
        "completed_tasks_count": completed_tasks,
        "total_tasks_count": total_tasks,
        "due_revisions_count": due_revisions,
        "consistency_days_30d": consistency_days,
        "scoring_config": MASTERY_CONFIG,
        "disclaimer": (
            "Mastery indicators reflect graded assessment evidence only—not general intelligence "
            "or page-view time. Diagnostic estimates are marked separately until confirmed by "
            "multiple assessments."
        ),
        "subject_breakdown": subject_breakdown,
        "topic_mastery": topic_details,
        "strongest_concepts": strongest,
        "weakest_concepts": weakest,
        "frequently_missed_topics": frequently_missed,
        "recommended_revision_topics": [
            t for t in assessed_topics if t["status_label"] in {"weak", "needs_practice"}
        ][:5],
        "completion_distribution": [
            {"name": "Strong", "value": sum(1 for t in topic_details if t["status_label"] == "strong")},
            {"name": "Good", "value": sum(1 for t in topic_details if t["status_label"] == "good")},
            {"name": "Needs Practice", "value": sum(1 for t in topic_details if t["status_label"] == "needs_practice")},
            {"name": "Weak", "value": sum(1 for t in topic_details if t["status_label"] == "weak")},
            {"name": "Not Assessed", "value": sum(1 for t in topic_details if t["status_label"] == "not_assessed")},
        ],
        "history": history,
        "insights": insights,
    }

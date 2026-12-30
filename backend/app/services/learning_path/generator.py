"""Personalized learning path generator and study schedule builder."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models.curriculum import Course, LearningMaterial, Subject, Topic
from app.models.learning import LearningPath, LearningTask, TopicMastery
from app.services.notifications.service import create_notification


def _topological_sort(topics: List[Topic]) -> List[Topic]:
    """Order topics respecting prerequisite_data dependencies, breaking ties by order_index."""
    by_id = {t.id: t for t in topics}
    by_title = {t.title.lower(): t.id for t in topics}
    in_deg = {t.id: 0 for t in topics}
    adj: Dict[int, List[int]] = {t.id: [] for t in topics}

    for t in topics:
        for pr in (t.prerequisite_data or []):
            p_id: Optional[int] = None
            if str(pr).isdigit() and int(pr) in by_id:
                p_id = int(pr)
            elif str(pr).strip().lower() in by_title:
                p_id = by_title[str(pr).strip().lower()]
            if p_id is not None and p_id != t.id and t.id not in adj[p_id]:
                adj[p_id].append(t.id)
                in_deg[t.id] += 1

    ready = sorted([tid for tid, deg in in_deg.items() if deg == 0], key=lambda x: by_id[x].order_index)
    queue = deque(ready)
    ordered: List[Topic] = []
    while queue:
        cur = queue.popleft()
        ordered.append(by_id[cur])
        for nxt in adj[cur]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                queue.append(nxt)

    # Append any cyclic leftovers safely
    if len(ordered) < len(topics):
        seen = {t.id for t in ordered}
        ordered.extend(sorted([t for t in topics if t.id not in seen], key=lambda x: x.order_index))
    return ordered


def _stage_name(idx: int, total: int, diff: str) -> str:
    if total <= 3:
        return ["Stage 1: Foundations", "Stage 2: Core Practice", "Stage 3: Mastery & Project"][min(idx, 2)]
    if diff == "beginner" and idx < 2:
        return "Stage 1: Fundamentals"
    if idx < max(2, total // 3):
        return "Stage 1: Fundamentals"
    if idx < max(3, (2 * total) // 3):
        return "Stage 2: Core Concepts & Practice"
    return "Stage 3: Applied Mastery"


def generate_learning_path(
    db: Session,
    user_id: int,
    goal: str,
    course_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    title: Optional[str] = None,
    weekly_hours: float = 7.0,
    target_completion_date: Optional[str] = None,
) -> LearningPath:
    """Build an editable, prerequisite-ordered roadmap with realistic non-overloaded task scheduling."""
    course: Optional[Course] = None
    topics: List[Topic] = []

    if course_id:
        course = db.query(Course).filter(Course.id == course_id).first()
        if course:
            topics = db.query(Topic).filter(Topic.course_id == course.id).order_by(Topic.order_index).all()
    elif subject_id:
        courses = db.query(Course).filter(Course.subject_id == subject_id).all()
        if courses:
            course = courses[0]
            topics = db.query(Topic).filter(Topic.course_id == course.id).order_by(Topic.order_index).all()

    if not topics:
        # Pick best matching course by goal keywords
        goal_low = goal.lower()
        for c in db.query(Course).all():
            subj = db.query(Subject).filter(Subject.id == c.subject_id).first()
            hay = f"{c.title} {c.description} {subj.name if subj else ''}".lower()
            if any(w in hay for w in goal_low.split() if len(w) >= 3):
                course = c
                topics = db.query(Topic).filter(Topic.course_id == c.id).order_by(Topic.order_index).all()
                break
    if not topics:
        course = db.query(Course).first()
        if course:
            topics = db.query(Topic).filter(Topic.course_id == course.id).order_by(Topic.order_index).all()

    ordered_topics = _topological_sort(topics)
    mastery_map = {
        m.topic_id: m
        for m in db.query(TopicMastery).filter(TopicMastery.user_id == user_id).all()
    }
    materials_by_topic: Dict[int, List[LearningMaterial]] = {}
    for mat in db.query(LearningMaterial).filter(LearningMaterial.is_approved.is_(True)).all():
        if mat.topic_id:
            materials_by_topic.setdefault(mat.topic_id, []).append(mat)

    stages_dict: Dict[str, List[Dict[str, Any]]] = {}
    max_daily_minutes = max(30, min(180, int((weekly_hours * 60) / 5)))
    schedule_day = utcnow().replace(hour=18, minute=0, second=0, microsecond=0)
    day_minutes_used = 0
    created_tasks: List[Dict[str, Any]] = []

    for idx, t in enumerate(ordered_topics):
        m = mastery_map.get(t.id)
        is_weak = bool(m and m.evidence_count > 0 and m.status_label in {"weak", "needs_practice"})
        is_strong = bool(m and m.evidence_count > 0 and m.status_label == "strong")
        priority = 1 if is_weak else (4 if is_strong else 2)
        est_min = int(t.estimated_minutes * (1.25 if is_weak else (0.6 if is_strong else 1.0)))
        stage = _stage_name(idx, len(ordered_topics), t.difficulty)

        mats = [
            {"id": mm.id, "title": mm.title, "url": mm.source_url, "type": mm.resource_type}
            for mm in materials_by_topic.get(t.id, [])[:3]
        ]

        stages_dict.setdefault(stage, []).append(
            {
                "topic_id": t.id,
                "title": t.title,
                "difficulty": t.difficulty,
                "estimated_minutes": est_min,
                "prerequisites": t.prerequisite_data or [],
                "mastery_status": m.status_label if m else "not_assessed",
                "mastery_score": round(m.mastery_score, 1) if m else None,
                "priority_note": (
                    "Prioritized — recent score below target"
                    if is_weak
                    else ("Light review — already strong" if is_strong else "Planned core module")
                ),
                "resources": mats,
                "learning_objectives": t.learning_objectives or [],
            }
        )

        # Schedule study task respecting daily cap (avoid over-scheduling)
        if day_minutes_used + est_min > max_daily_minutes and day_minutes_used > 0:
            schedule_day += timedelta(days=1)
            day_minutes_used = 0
        task_time = schedule_day
        day_minutes_used += est_min
        created_tasks.append(
            {
                "topic_id": t.id,
                "title": f"{'Review' if is_strong else 'Study'}: {t.title}",
                "description": t.description or f"Work through objectives for {t.title}.",
                "task_type": "revision" if is_strong else "learn",
                "stage_title": stage,
                "estimated_minutes": est_min,
                "priority": priority,
                "scheduled_at": task_time,
            }
        )
        # Add practice/quiz follow-up for weak or core topics
        if not is_strong:
            if day_minutes_used + 20 > max_daily_minutes:
                schedule_day += timedelta(days=1)
                day_minutes_used = 0
            day_minutes_used += 20
            created_tasks.append(
                {
                    "topic_id": t.id,
                    "title": f"Practice Quiz: {t.title}",
                    "description": f"Verify understanding of {t.title} with an adaptive quiz (mastery updates only via assessment).",
                    "task_type": "quiz",
                    "stage_title": stage,
                    "estimated_minutes": 20,
                    "priority": priority,
                    "scheduled_at": schedule_day,
                }
            )

    # Final milestone & project stage
    final_stage = "Stage 4: Practical Project & Final Assessment"
    stages_dict[final_stage] = [
        {
            "topic_id": ordered_topics[-1].id if ordered_topics else None,
            "title": f"Applied Capstone: {goal[:60]}",
            "difficulty": "intermediate",
            "estimated_minutes": 90,
            "prerequisites": [t.title for t in ordered_topics[-2:]] if ordered_topics else [],
            "mastery_status": "not_assessed",
            "mastery_score": None,
            "priority_note": "Synthesize all stages into a working mini-project.",
            "resources": [],
            "learning_objectives": ["Integrate core concepts into an end-to-end solution."],
        }
    ]
    schedule_day += timedelta(days=1)
    created_tasks.append(
        {
            "topic_id": None,
            "title": f"Final Assessment: {course.title if course else goal[:50]}",
            "description": "Complete a comprehensive assessment to verify progress across all modules.",
            "task_type": "project",
            "stage_title": final_stage,
            "estimated_minutes": 60,
            "priority": 2,
            "scheduled_at": schedule_day,
        }
    )

    roadmap_data = {
        "stages": [{"title": k, "items": v} for k, v in stages_dict.items()],
        "milestones": [f"Complete {k}" for k in stages_dict.keys()],
        "total_estimated_minutes": sum(t["estimated_minutes"] for t in created_tasks),
        "weekly_hours": weekly_hours,
        "daily_cap_minutes": max_daily_minutes,
        "note": "Completing a study task marks it done in your schedule; topic mastery updates only from graded assessments.",
    }

    lp = LearningPath(
        user_id=user_id,
        course_id=course.id if course else None,
        title=title or (f"{course.title} Roadmap" if course else f"Path: {goal[:80]}"),
        goal=goal,
        target_completion_date=target_completion_date,
        weekly_hours=weekly_hours,
        roadmap_data=roadmap_data,
        status="active",
    )
    db.add(lp)
    db.flush()

    for td in created_tasks:
        db.add(LearningTask(learning_path_id=lp.id, user_id=user_id, **td))

    create_notification(
        db,
        user_id=user_id,
        title="Learning Path Created",
        message=f"'{lp.title}' is ready with {len(created_tasks)} scheduled study tasks capped at ~{max_daily_minutes} min/day.",
        category="milestone",
        link_url="/learning-path",
    )
    db.commit()
    db.refresh(lp)
    return lp

"""Hybrid personalized recommendation engine with configurable heuristic weights.

Starting heuristics (not scientifically validated constants):
  - Knowledge gap:               30%
  - Prerequisite importance:     25%
  - Learning goal relevance:     20%
  - Difficulty suitability:      15%
  - Format & language match:     10%
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.curriculum import Course, LearningMaterial, Subject, Topic
from app.models.learning import Recommendation, TopicMastery
from app.models.user import StudentProfile
from app.services.ai.provider import llm_adapter
from app.services.rag.embeddings import cosine_similarity, embed_text

RECOMMENDATION_WEIGHTS = {
    "knowledge_gap": 0.30,
    "prerequisite_importance": 0.25,
    "goal_relevance": 0.20,
    "difficulty_suitability": 0.15,
    "format_language": 0.10,
}

DIFF_LEVEL = {"beginner": 1, "intermediate": 2, "advanced": 3}


def _prerequisite_importance_map(topics: List[Topic]) -> Dict[int, float]:
    """Count how many downstream topics depend on each topic."""
    title_to_id = {t.title.lower(): t.id for t in topics}
    dependents = {t.id: 0 for t in topics}
    for t in topics:
        for prereq in (t.prerequisite_data or []):
            p_str = str(prereq).strip().lower()
            if p_str in title_to_id:
                dependents[title_to_id[p_str]] = dependents.get(title_to_id[p_str], 0) + 1
            elif str(prereq).isdigit() and int(prereq) in dependents:
                dependents[int(prereq)] += 1
    max_dep = max(dependents.values(), default=1) or 1
    return {tid: min(1.0, (count / max_dep) * 0.8 + (0.2 if count > 0 else 0.05)) for tid, count in dependents.items()}


def _build_reason(
    topic: Topic,
    subject_name: str,
    mastery: Optional[TopicMastery],
    prereq_score: float,
    goal_score: float,
    format_pref: str,
) -> str:
    parts: List[str] = []
    if mastery and mastery.evidence_count > 0:
        if mastery.status_label in {"weak", "needs_practice"}:
            basis = "preliminary diagnostic estimate" if mastery.confidence_level == "diagnostic_estimate" else "recent assessment performance"
            parts.append(
                f"your {basis} in {topic.title} ({mastery.mastery_score:.0f}%) is below target"
            )
        elif mastery.status_label == "good":
            parts.append(f"you are progressing well in {topic.title} ({mastery.mastery_score:.0f}%) and ready to solidify it")
    else:
        parts.append(f"{topic.title} in {subject_name} has not been assessed yet")

    if prereq_score >= 0.45:
        parts.append("this concept unlocks downstream modules in your curriculum")
    if goal_score >= 0.45:
        parts.append("it aligns strongly with your stated learning goals")
    if format_pref:
        parts.append(f"paired with a {format_pref} resource matching your preference")

    if llm_adapter.is_available:
        llm_reason = llm_adapter.generate_text(
            system_prompt="Write one concise, supportive sentence explaining why a student should study this topic next. Be factual and do not invent scores.",
            messages=[{"role": "user", "content": f"Topic: {topic.title}. Subject: {subject_name}. Signals: {'; '.join(parts)}."}],
            max_tokens=80,
            temperature=0.2,
        )
        if llm_reason and len(llm_reason) < 280:
            return llm_reason.strip()

    sentence = ", and ".join(parts[:2])
    if len(parts) > 2:
        sentence += f" ({parts[2]})"
    return f"Recommended because {sentence}."


def generate_recommendations(db: Session, user_id: int, limit: int = 8) -> List[Recommendation]:
    """Generate and persist hybrid ranked recommendations with transparent breakdowns."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    interests = [s.lower() for s in (profile.subjects_of_interest or [])] if profile else []
    goals_text = " ".join((profile.learning_goals or []) + (profile.subjects_of_interest or [])) if profile else ""
    goal_vec = embed_text(goals_text) if goals_text.strip() else None
    pref_formats = [f.lower() for f in (profile.preferred_formats or [])] if profile else []
    pref_lang = (profile.preferred_language or "English").lower() if profile else "english"
    pref_diff = (profile.difficulty_preference or "adaptive").lower() if profile else "adaptive"
    daily_minutes = profile.daily_study_minutes if profile else 60

    topic_rows = (
        db.query(Topic, Course, Subject)
        .join(Course, Topic.course_id == Course.id)
        .join(Subject, Course.subject_id == Subject.id)
        .all()
    )
    all_topics = [r[0] for r in topic_rows]
    prereq_map = _prerequisite_importance_map(all_topics)

    mastery_map = {
        m.topic_id: m
        for m in db.query(TopicMastery).filter(TopicMastery.user_id == user_id).all()
    }
    materials_by_topic: Dict[int, List[LearningMaterial]] = {}
    for mat in db.query(LearningMaterial).filter(LearningMaterial.is_approved.is_(True)).all():
        if mat.topic_id is not None:
            materials_by_topic.setdefault(mat.topic_id, []).append(mat)

    candidates: List[Dict[str, Any]] = []
    for topic, course, subject in topic_rows:
        m = mastery_map.get(topic.id)

        # 1. Knowledge gap (0..1)
        if m is None or m.evidence_count == 0:
            # Encourage assessing interested or foundational topics, slightly lower than confirmed weak topics
            knowledge_gap = 0.68 if (subject.name.lower() in interests or topic.order_index <= 1) else 0.45
        else:
            knowledge_gap = max(0.05, min(1.0, (100.0 - m.mastery_score) / 100.0))
            if m.repeated_mistake_count > 0:
                knowledge_gap = min(1.0, knowledge_gap + 0.12)

        # 2. Prerequisite importance (0..1)
        prereq_score = prereq_map.get(topic.id, 0.05)

        # 3. Learning goal relevance (semantic + keyword)
        topic_text = f"{subject.name} {course.title} {topic.title} {topic.description} {' '.join(topic.keywords or [])}"
        goal_score = 0.3
        if subject.name.lower() in interests or any(i in topic_text.lower() for i in interests if i):
            goal_score = max(goal_score, 0.78)
        if goal_vec is not None:
            sim = max(0.0, cosine_similarity(goal_vec, embed_text(topic_text)))
            goal_score = max(goal_score, min(1.0, 0.25 + sim * 1.15))

        # 4. Difficulty suitability
        t_level = DIFF_LEVEL.get(topic.difficulty, 1)
        if pref_diff == "adaptive":
            if m and m.evidence_count > 0:
                target_level = 1 if m.mastery_score < 50 else (2 if m.mastery_score < 78 else 3)
            else:
                target_level = 1
        else:
            target_level = DIFF_LEVEL.get(pref_diff, 1)
        diff_suit = max(0.2, 1.0 - abs(t_level - target_level) * 0.35)
        if topic.estimated_minutes > daily_minutes * 1.5:
            diff_suit = max(0.15, diff_suit - 0.12)

        # 5. Format and language match
        mats = materials_by_topic.get(topic.id, [])
        chosen_mat: Optional[LearningMaterial] = None
        fmt_lang_score = 0.55
        if mats:
            def _mat_rank(mat: LearningMaterial) -> float:
                s = mat.quality_score
                if pref_formats and mat.resource_type.lower() in pref_formats:
                    s += 0.4
                if mat.language.lower() == pref_lang:
                    s += 0.2
                return s
            mats_sorted = sorted(mats, key=_mat_rank, reverse=True)
            chosen_mat = mats_sorted[0]
            fmt_lang_score = 0.5
            if chosen_mat.language.lower() == pref_lang:
                fmt_lang_score += 0.25
            if not pref_formats or chosen_mat.resource_type.lower() in pref_formats:
                fmt_lang_score += 0.25

        # Weighted score out of 100
        total = (
            knowledge_gap * RECOMMENDATION_WEIGHTS["knowledge_gap"]
            + prereq_score * RECOMMENDATION_WEIGHTS["prerequisite_importance"]
            + goal_score * RECOMMENDATION_WEIGHTS["goal_relevance"]
            + diff_suit * RECOMMENDATION_WEIGHTS["difficulty_suitability"]
            + fmt_lang_score * RECOMMENDATION_WEIGHTS["format_language"]
        ) * 100.0

        # Skip topics already strongly confirmed unless few options exist
        if m and m.status_label == "strong" and m.confidence_level == "confirmed":
            total *= 0.55

        candidates.append(
            {
                "topic": topic,
                "subject": subject,
                "mastery": m,
                "material": chosen_mat,
                "score": round(total, 1),
                "breakdown": {
                    "knowledge_gap": round(knowledge_gap * 100, 1),
                    "prerequisite_importance": round(prereq_score * 100, 1),
                    "goal_relevance": round(goal_score * 100, 1),
                    "difficulty_suitability": round(diff_suit * 100, 1),
                    "format_language": round(fmt_lang_score * 100, 1),
                    "weights": RECOMMENDATION_WEIGHTS,
                },
                "prereq_score": prereq_score,
                "goal_score": goal_score,
            }
        )

    candidates.sort(key=lambda x: x["score"], reverse=True)

    # Refresh active recommendations
    db.query(Recommendation).filter(
        Recommendation.user_id == user_id, Recommendation.status == "active"
    ).delete()

    created: List[Recommendation] = []
    for c in candidates[:limit]:
        mat = c["material"]
        reason = _build_reason(
            c["topic"],
            c["subject"].name,
            c["mastery"],
            c["prereq_score"],
            c["goal_score"],
            mat.resource_type if mat else "",
        )
        rec = Recommendation(
            user_id=user_id,
            topic_id=c["topic"].id,
            material_id=mat.id if mat else None,
            title=c["topic"].title,
            subject_name=c["subject"].name,
            difficulty=c["topic"].difficulty,
            estimated_minutes=c["topic"].estimated_minutes,
            score=c["score"],
            score_breakdown=c["breakdown"],
            reason=reason,
            status="active",
        )
        db.add(rec)
        created.append(rec)
    db.commit()
    for r in created:
        db.refresh(r)
    return created

"""Subjects, courses, enrollments, and topics routes."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.curriculum import Course, Enrollment, Subject, Topic
from app.models.learning import TopicMastery
from app.models.user import User
from app.schemas.learning import CourseCreate, CourseOut, SubjectCreate, SubjectOut, TopicCreate, TopicOut
from app.utils.sanitize import slugify

router = APIRouter(prefix="/api", tags=["curriculum"])


@router.get("/subjects", response_model=List[SubjectOut])
def list_subjects(db: Session = Depends(get_db), user: Optional[User] = Depends(get_optional_user)):
    q = db.query(Subject)
    if user is None:
        q = q.filter(Subject.is_custom.is_(False))
    else:
        q = q.filter((Subject.is_custom.is_(False)) | (Subject.created_by_user_id == user.id))
    subjects = q.order_by(Subject.is_custom.asc(), Subject.name.asc()).all()
    out: List[SubjectOut] = []
    for s in subjects:
        courses = db.query(Course).filter(Course.subject_id == s.id).all()
        c_ids = [c.id for c in courses]
        t_cnt = db.query(Topic).filter(Topic.course_id.in_(c_ids)).count() if c_ids else 0
        out.append(
            SubjectOut(
                id=s.id,
                name=s.name,
                slug=s.slug,
                description=s.description,
                category=s.category,
                icon=s.icon,
                is_custom=s.is_custom,
                course_count=len(courses),
                topic_count=t_cnt,
            )
        )
    return out


@router.post("/subjects", response_model=SubjectOut, status_code=201)
def create_subject(payload: SubjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.query(Subject).filter(Subject.name.ilike(payload.name.strip())).first()
    if existing:
        raise HTTPException(status_code=409, detail="A subject with this name already exists.")
    subj = Subject(
        name=payload.name.strip(),
        slug=slugify(payload.name) + f"-{user.id}",
        description=payload.description,
        category=payload.category,
        icon=payload.icon,
        is_custom=(user.role == "student"),
        created_by_user_id=user.id,
    )
    db.add(subj)
    db.commit()
    db.refresh(subj)
    return SubjectOut(
        id=subj.id,
        name=subj.name,
        slug=subj.slug,
        description=subj.description,
        category=subj.category,
        icon=subj.icon,
        is_custom=subj.is_custom,
        course_count=0,
        topic_count=0,
    )


@router.get("/courses", response_model=List[CourseOut])
def list_courses(
    subject_id: Optional[int] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Course)
    if subject_id:
        q = q.filter(Course.subject_id == subject_id)
    courses = q.order_by(Course.id.asc()).all()
    enrolled_ids = {
        e.course_id for e in db.query(Enrollment).filter(Enrollment.user_id == user.id).all()
    }
    mastery_map = {
        m.topic_id: m for m in db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()
    }
    out: List[CourseOut] = []
    for c in courses:
        subj = db.query(Subject).filter(Subject.id == c.subject_id).first()
        topics = [
            TopicOut(
                id=t.id,
                course_id=t.course_id,
                parent_topic_id=t.parent_topic_id,
                title=t.title,
                description=t.description,
                order_index=t.order_index,
                difficulty=t.difficulty,
                estimated_minutes=t.estimated_minutes,
                prerequisite_data=t.prerequisite_data or [],
                learning_objectives=t.learning_objectives or [],
                keywords=t.keywords or [],
                summary_notes=t.summary_notes,
                mastery_score=mastery_map[t.id].mastery_score if t.id in mastery_map else None,
                mastery_status=mastery_map[t.id].status_label if t.id in mastery_map else "not_assessed",
                confidence_level=mastery_map[t.id].confidence_level if t.id in mastery_map else "unassessed",
            )
            for t in c.topics
        ]
        out.append(
            CourseOut(
                id=c.id,
                subject_id=c.subject_id,
                subject_name=subj.name if subj else "",
                title=c.title,
                description=c.description,
                difficulty=c.difficulty,
                estimated_hours=c.estimated_hours,
                is_published=c.is_published,
                enrolled=(c.id in enrolled_ids),
                topic_count=len(topics),
                topics=topics,
            )
        )
    return out


@router.post("/courses", response_model=CourseOut, status_code=201)
def create_course(payload: CourseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subj = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Subject not found.")
    course = Course(
        subject_id=subj.id,
        title=payload.title.strip(),
        description=payload.description,
        difficulty=payload.difficulty,
        estimated_hours=payload.estimated_hours,
        is_published=True,
        created_by_user_id=user.id,
    )
    db.add(course)
    db.flush()
    db.add(Enrollment(user_id=user.id, course_id=course.id, status="active"))
    db.commit()
    db.refresh(course)
    return CourseOut(
        id=course.id,
        subject_id=course.subject_id,
        subject_name=subj.name,
        title=course.title,
        description=course.description,
        difficulty=course.difficulty,
        estimated_hours=course.estimated_hours,
        is_published=course.is_published,
        enrolled=True,
        topic_count=0,
        topics=[],
    )


@router.post("/courses/{course_id}/enroll")
def enroll_course(course_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    existing = db.query(Enrollment).filter(
        Enrollment.user_id == user.id, Enrollment.course_id == course_id
    ).first()
    if not existing:
        db.add(Enrollment(user_id=user.id, course_id=course_id, status="active"))
        db.commit()
    return {"enrolled": True, "course_id": course_id}


@router.get("/topics", response_model=List[TopicOut])
def list_topics(
    course_id: Optional[int] = Query(default=None),
    subject_id: Optional[int] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Topic)
    if course_id:
        q = q.filter(Topic.course_id == course_id)
    elif subject_id:
        c_ids = [c.id for c in db.query(Course.id).filter(Course.subject_id == subject_id).all()]
        if not c_ids:
            return []
        q = q.filter(Topic.course_id.in_(c_ids))
    topics = q.order_by(Topic.course_id.asc(), Topic.order_index.asc()).all()
    mastery_map = {
        m.topic_id: m for m in db.query(TopicMastery).filter(TopicMastery.user_id == user.id).all()
    }
    return [
        TopicOut(
            id=t.id,
            course_id=t.course_id,
            parent_topic_id=t.parent_topic_id,
            title=t.title,
            description=t.description,
            order_index=t.order_index,
            difficulty=t.difficulty,
            estimated_minutes=t.estimated_minutes,
            prerequisite_data=t.prerequisite_data or [],
            learning_objectives=t.learning_objectives or [],
            keywords=t.keywords or [],
            summary_notes=t.summary_notes,
            mastery_score=mastery_map[t.id].mastery_score if t.id in mastery_map else None,
            mastery_status=mastery_map[t.id].status_label if t.id in mastery_map else "not_assessed",
            confidence_level=mastery_map[t.id].confidence_level if t.id in mastery_map else "unassessed",
        )
        for t in topics
    ]


@router.post("/topics", response_model=TopicOut, status_code=201)
def create_topic(payload: TopicCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == payload.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    if user.role == "student" and course.created_by_user_id not in {None, user.id}:
        raise HTTPException(status_code=403, detail="You can only add topics to courses you created.")
    topic = Topic(**payload.model_dump())
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return TopicOut(
        id=topic.id,
        course_id=topic.course_id,
        parent_topic_id=topic.parent_topic_id,
        title=topic.title,
        description=topic.description,
        order_index=topic.order_index,
        difficulty=topic.difficulty,
        estimated_minutes=topic.estimated_minutes,
        prerequisite_data=topic.prerequisite_data or [],
        learning_objectives=topic.learning_objectives or [],
        keywords=topic.keywords or [],
        summary_notes=topic.summary_notes,
        mastery_score=None,
        mastery_status="not_assessed",
        confidence_level="unassessed",
    )

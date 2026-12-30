"""Curriculum, resource, document, tutor, quiz, learning path, and revision schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# --- Subjects / Courses / Topics ---

class SubjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field(default="", max_length=2000)
    category: str = Field(default="General", max_length=80)
    icon: str = Field(default="BookOpen", max_length=40)


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str
    category: str
    icon: str
    is_custom: bool
    course_count: int = 0
    topic_count: int = 0


class CourseCreate(BaseModel):
    subject_id: int
    title: str = Field(..., min_length=2, max_length=180)
    description: str = Field(default="", max_length=3000)
    difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    estimated_hours: float = Field(default=10.0, ge=0.5, le=500.0)


class TopicCreate(BaseModel):
    course_id: int
    parent_topic_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=180)
    description: str = Field(default="", max_length=2000)
    order_index: int = 0
    difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    estimated_minutes: int = Field(default=45, ge=5, le=600)
    prerequisite_data: List[str] = Field(default_factory=list)
    learning_objectives: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    summary_notes: str = ""


class TopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    parent_topic_id: Optional[int] = None
    title: str
    description: str
    order_index: int
    difficulty: str
    estimated_minutes: int
    prerequisite_data: List[Any] = Field(default_factory=list)
    learning_objectives: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    summary_notes: str = ""
    mastery_score: Optional[float] = None
    mastery_status: Optional[str] = None
    confidence_level: Optional[str] = None


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    subject_name: str = ""
    title: str
    description: str
    difficulty: str
    estimated_hours: float
    is_published: bool
    enrolled: bool = False
    topic_count: int = 0
    topics: List[TopicOut] = Field(default_factory=list)


# --- Resources ---

class ResourceSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=200)
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    resource_type: Optional[str] = None
    difficulty: Optional[str] = None
    language: str = "English"
    max_results: int = Field(default=12, ge=1, le=30)
    include_live_web: bool = True


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: Optional[int] = None
    subject_id: Optional[int] = None
    title: str
    description: str
    resource_type: str
    source_url: str
    source_name: str
    author: Optional[str] = None
    difficulty: str
    language: str
    estimated_minutes: Optional[int] = None
    is_free: bool
    publication_date: Optional[str] = None
    verification_status: str
    quality_score: float
    content_snippet: str = ""
    retrieved_at: datetime
    is_saved: bool = False
    rank_score: Optional[float] = None
    rank_reason: Optional[str] = None


class ResourceSaveRequest(BaseModel):
    material_id: int


class ResourceCreateAdmin(BaseModel):
    topic_id: Optional[int] = None
    subject_id: Optional[int] = None
    title: str = Field(..., min_length=3, max_length=300)
    description: str = ""
    resource_type: str = "documentation"
    source_url: str = Field(..., min_length=8, max_length=1024)
    source_name: str = "Official Documentation"
    difficulty: str = "beginner"
    language: str = "English"
    estimated_minutes: Optional[int] = None
    is_free: bool = True


# --- Documents & Syllabus ---

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    mime_type: str
    file_size_bytes: int
    file_ext: str
    page_count: Optional[int] = None
    doc_kind: str
    status: str
    error_message: str = ""
    doc_metadata: Dict[str, Any] = Field(default_factory=dict)
    chunk_count: int = 0
    uploaded_at: datetime


class SyllabusConfirmRequest(BaseModel):
    subject_name: str = Field(..., min_length=2, max_length=120)
    course_title: str = Field(..., min_length=2, max_length=180)
    difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    modules: List[Dict[str, Any]] = Field(default_factory=list)


# --- AI Tutor ---

class TutorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[int] = None
    mode: str = Field(
        default="simple",
        pattern="^(simple|step_by_step|practice|socratic|revision|code)$",
    )
    document_ids: List[int] = Field(default_factory=list)
    topic_id: Optional[int] = None


class TutorMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    mode: str
    source_references: List[Dict[str, Any]] = Field(default_factory=list)
    knowledge_basis: str
    suggested_followups: List[str] = Field(default_factory=list)
    created_at: datetime


class TutorConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    mode: str
    document_ids: List[int] = Field(default_factory=list)
    topic_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    messages: List[TutorMessageOut] = Field(default_factory=list)


# --- Quizzes & Assessments ---

class QuizGenerateRequest(BaseModel):
    course_id: Optional[int] = None
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic_ids: List[int] = Field(default_factory=list)
    difficulty: str = Field(default="adaptive", pattern="^(beginner|intermediate|advanced|adaptive)$")
    question_count: int = Field(default=6, ge=2, le=20)
    assessment_type: str = Field(
        default="adaptive_quiz",
        pattern="^(diagnostic|adaptive_quiz|practice|revision_quiz)$",
    )
    question_types: List[str] = Field(default_factory=list)
    time_limit_minutes: Optional[int] = Field(default=None, ge=1, le=180)
    document_id: Optional[int] = None


class QuestionPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: Optional[int] = None
    topic_title: str = ""
    order_index: int
    question_type: str
    question_text: str
    options: Optional[List[str]] = None
    learning_objective: str
    difficulty: str
    flagged_for_review: bool = False


class QuestionResultOut(QuestionPublicOut):
    correct_answer: str
    explanation: str
    source_reference: Optional[Dict[str, Any]] = None
    user_answer: str = ""
    is_correct: Optional[bool] = None
    score: float = 0.0
    feedback: str = ""
    needs_manual_review: bool = False


class QuizOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: Optional[int] = None
    topic_id: Optional[int] = None
    title: str
    assessment_type: str
    difficulty: str
    total_questions: int
    time_limit_minutes: Optional[int] = None
    status: str
    score_percent: Optional[float] = None
    correct_count: Optional[int] = None
    feedback_summary: Optional[str] = None
    started_at: datetime
    submitted_at: Optional[datetime] = None
    questions: List[QuestionPublicOut] = Field(default_factory=list)


class QuizAnswerItem(BaseModel):
    question_id: int
    answer: str = Field(default="", max_length=4000)
    flagged_for_review: bool = False


class QuizSubmitRequest(BaseModel):
    answers: List[QuizAnswerItem] = Field(default_factory=list)


# --- Learning Paths & Tasks ---

class LearningPathGenerateRequest(BaseModel):
    course_id: Optional[int] = None
    subject_id: Optional[int] = None
    title: Optional[str] = Field(default=None, max_length=220)
    goal: str = Field(..., min_length=3, max_length=600)
    weekly_hours: float = Field(default=7.0, ge=1.0, le=60.0)
    target_completion_date: Optional[str] = Field(default=None, max_length=32)


class LearningPathUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=220)
    goal: Optional[str] = Field(default=None, max_length=600)
    status: Optional[str] = Field(default=None, pattern="^(active|completed|paused)$")
    weekly_hours: Optional[float] = Field(default=None, ge=1.0, le=60.0)
    target_completion_date: Optional[str] = None
    roadmap_data: Optional[Dict[str, Any]] = None


class TaskCreateRequest(BaseModel):
    learning_path_id: Optional[int] = None
    topic_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=240)
    description: str = ""
    task_type: str = Field(default="custom", pattern="^(learn|practice|quiz|revision|project|custom)$")
    estimated_minutes: int = Field(default=45, ge=5, le=480)
    priority: int = Field(default=2, ge=1, le=5)
    scheduled_at: Optional[datetime] = None


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=240)
    scheduled_at: Optional[datetime] = None
    status: Optional[str] = Field(default=None, pattern="^(pending|in_progress|completed|skipped)$")
    notes: Optional[str] = Field(default=None, max_length=5000)
    estimated_minutes: Optional[int] = Field(default=None, ge=5, le=480)
    priority: Optional[int] = Field(default=None, ge=1, le=5)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    learning_path_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic_title: str = ""
    title: str
    description: str
    task_type: str
    stage_title: Optional[str] = None
    estimated_minutes: int
    priority: int
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: str
    notes: str = ""


class LearningPathOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: Optional[int] = None
    title: str
    goal: str
    target_completion_date: Optional[str] = None
    weekly_hours: float
    roadmap_data: Dict[str, Any] = Field(default_factory=dict)
    status: str
    progress_percent: float = 0.0
    created_at: datetime
    updated_at: datetime
    tasks: List[TaskOut] = Field(default_factory=list)


# --- Recommendations & Revision ---

class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: Optional[int] = None
    material_id: Optional[int] = None
    title: str
    subject_name: str
    difficulty: str
    estimated_minutes: int
    score: float
    score_breakdown: Dict[str, Any] = Field(default_factory=dict)
    reason: str
    status: str
    material_url: Optional[str] = None
    material_type: Optional[str] = None


class RevisionScheduleRequest(BaseModel):
    topic_id: int
    next_review_at: Optional[datetime] = None
    flashcard_front: Optional[str] = None
    flashcard_back: Optional[str] = None


class RevisionCompleteRequest(BaseModel):
    revision_id: int
    quality: int = Field(..., ge=0, le=5)  # SM-2 quality 0 (forgot) to 5 (effortless recall)


class RevisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: int
    topic_title: str = ""
    subject_name: str = ""
    next_review_at: datetime
    repetition_count: int
    review_interval_days: int
    ease_factor: float
    last_result: Optional[str] = None
    flashcard_front: str
    flashcard_back: str
    missed_question_hint: str
    status: str
    is_due: bool = False

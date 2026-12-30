"""Export all SQLAlchemy models so metadata.create_all and Alembic discover them."""

from app.models.curriculum import (
    Course,
    Enrollment,
    IngestionLog,
    LearningMaterial,
    Subject,
    Topic,
)
from app.models.learning import (
    Assessment,
    AssessmentResponse,
    LearningPath,
    LearningTask,
    Question,
    Recommendation,
    RevisionSchedule,
    TopicMastery,
)
from app.models.tutor import (
    DocumentChunk,
    TutorConversation,
    TutorMessage,
    UploadedDocument,
)
from app.models.user import (
    Notification,
    PasswordResetToken,
    SavedResource,
    StudentProfile,
    StudyNote,
    User,
)

__all__ = [
    "User",
    "PasswordResetToken",
    "StudentProfile",
    "Notification",
    "StudyNote",
    "SavedResource",
    "Subject",
    "Course",
    "Enrollment",
    "Topic",
    "LearningMaterial",
    "IngestionLog",
    "UploadedDocument",
    "DocumentChunk",
    "TutorConversation",
    "TutorMessage",
    "Assessment",
    "Question",
    "AssessmentResponse",
    "TopicMastery",
    "LearningPath",
    "LearningTask",
    "Recommendation",
    "RevisionSchedule",
]

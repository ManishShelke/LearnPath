"""Auth, user, and profile schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default="student")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    onboarding_completed: bool = False


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    education_level: Optional[str] = Field(default=None, max_length=80)
    course: Optional[str] = Field(default=None, max_length=160)
    semester: Optional[str] = Field(default=None, max_length=80)
    institution: Optional[str] = Field(default=None, max_length=180)
    preferred_language: Optional[str] = Field(default=None, max_length=40)
    subjects_of_interest: Optional[List[str]] = None
    learning_goals: Optional[List[str]] = None
    daily_study_minutes: Optional[int] = Field(default=None, ge=10, le=600)
    weekly_availability_hours: Optional[float] = Field(default=None, ge=0.5, le=80.0)
    weekly_availability: Optional[Dict[str, Any]] = None
    target_completion_date: Optional[str] = Field(default=None, max_length=32)
    preferred_formats: Optional[List[str]] = None
    difficulty_preference: Optional[str] = Field(default=None, pattern="^(beginner|intermediate|advanced|adaptive)$")


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str = ""
    email: str = ""
    role: str = "student"
    education_level: Optional[str] = None
    course: Optional[str] = None
    semester: Optional[str] = None
    institution: Optional[str] = None
    preferred_language: str = "English"
    subjects_of_interest: List[str] = Field(default_factory=list)
    learning_goals: List[str] = Field(default_factory=list)
    daily_study_minutes: int = 60
    weekly_availability_hours: float = 7.0
    weekly_availability: Dict[str, Any] = Field(default_factory=dict)
    target_completion_date: Optional[str] = None
    preferred_formats: List[str] = Field(default_factory=list)
    difficulty_preference: str = "adaptive"
    onboarding_completed: bool = False
    study_streak_days: int = 0
    last_study_date: Optional[str] = None
    updated_at: Optional[datetime] = None


class OnboardingCompleteRequest(ProfileUpdateRequest):
    pass


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    category: str
    link_url: Optional[str] = None
    is_read: bool
    created_at: datetime


class StudyNoteCreate(BaseModel):
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(default="", max_length=20000)


class StudyNoteUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    content: Optional[str] = Field(default=None, max_length=20000)


class StudyNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    title: str
    content: str
    created_at: datetime
    updated_at: datetime

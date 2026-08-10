from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: Optional[str] = ""


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_onboarded: bool
    xp: int
    streak: int
    created_at: datetime

    model_config = {"from_attributes": True}


class SubjectIn(BaseModel):
    name: str
    skill_level: str = "Beginner"
    color: Optional[str] = None


class SubjectOut(BaseModel):
    id: int
    user_id: int
    name: str
    skill_level: str
    color: str
    topics: List["TopicOut"] = []

    model_config = {"from_attributes": True}


class TopicIn(BaseModel):
    name: str
    subject_id: int = 0


class OnboardingTopicIn(BaseModel):
    name: str


class SubjectIn(BaseModel):
    name: str
    skill_level: str = "Beginner"
    color: Optional[str] = None
    topics: List[OnboardingTopicIn] = []


class TopicOut(BaseModel):
    id: int
    subject_id: int
    name: str
    mastery: float

    model_config = {"from_attributes": True}


class ProfileIn(BaseModel):
    name: str = ""
    education_level: str = ""
    learning_style: str = ""
    target_score: int = 0
    exam_date: str = ""
    daily_study_minutes: int = 120
    goals: str = ""


class ProfileOut(BaseModel):
    name: str
    education_level: str
    learning_style: str
    target_score: int
    exam_date: str
    daily_study_minutes: int
    goals: str

    model_config = {"from_attributes": True}


class OnboardingIn(BaseModel):
    name: str
    education_level: str
    learning_style: str = "Visual"
    target_score: int = 0
    exam_date: str = ""
    daily_study_minutes: int = 120
    goals: str = ""
    subjects: List[SubjectIn] = []


class OnboardingOut(BaseModel):
    user: UserOut
    profile: ProfileOut
    subjects: List[SubjectOut] = []


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class UserSettingsIn(BaseModel):
    ai_provider: Optional[str] = None
    theme: Optional[str] = None
    notifications_enabled: Optional[bool] = None
    learning_style: Optional[str] = None
    daily_study_minutes: Optional[int] = None


class UserSettingsOut(BaseModel):
    ai_provider: str
    theme: str
    notifications_enabled: bool
    learning_style: str
    daily_study_minutes: int


SubjectOut.model_rebuild()

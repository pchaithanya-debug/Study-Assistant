from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class CodingAnalyzeIn(BaseModel):
    language: str = "python"
    code: str
    problem: str = ""
    mode: str = "explain"  # explain|bugs|hints|tests|improve|optimize|solution|concept


class CodingAnalyzeOut(BaseModel):
    response: str
    session_id: Optional[int] = None


class VoiceTranscribeIn(BaseModel):
    audio_base64: str = ""


class VoiceSpeakIn(BaseModel):
    text: str


class VoiceStatusOut(BaseModel):
    whisper_available: bool
    piper_available: bool
    transcribe: bool
    speak: bool


class ChatOut(BaseModel):
    reply: str


class AchievementOut(BaseModel):
    id: Optional[int] = None
    code: str
    title: str
    description: str
    icon: str
    xp_reward: int
    unlocked_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    type: str
    is_read: bool
    link: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RecommendationOut(BaseModel):
    id: Optional[int] = None
    title: str
    message: str
    category: str
    priority: int = 1
    link: str = ""
    is_actioned: bool = False
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ChallengeOut(BaseModel):
    id: int
    date: str
    subject: str
    topic: str
    title: str
    question_count: int
    duration_minutes: int
    xp_reward: int
    status: str

    model_config = {"from_attributes": True}


class SearchResult(BaseModel):
    type: str
    id: int
    title: str
    subtitle: str = ""
    link: str = ""


class DashboardOut(BaseModel):
    greeting: str
    overall_progress: float
    streak: int
    xp: int
    level: int
    xp_to_next_level: int
    total_study_minutes: int
    week_study_minutes: int
    quizzes_taken: int
    avg_quiz_score: Optional[float] = None
    strongest_subject: Optional[str] = None
    weakest_topic: Optional[str] = None
    today_minutes_planned: int
    today_tasks: List[dict] = []
    recent_activity: List[dict] = []
    recommendations: List[RecommendationOut] = []
    achievements: List[AchievementOut] = []
    challenge: Optional[ChallengeOut] = None
    due_flashcards: int = 0
    subject_mastery: List[dict] = []
    recent_quiz_score: Optional[float] = None


class TopicPerformance(BaseModel):
    topic: str
    subject: str = ""
    attempts: int
    correct: int
    accuracy: float
    status: str
    last_percentage: Optional[float] = None


class SubjectPerformance(BaseModel):
    subject: str
    topic_count: int
    quizzes_taken: int
    avg_accuracy: float
    mastery: float
    status: str = ""


class AnalyticsOut(BaseModel):
    overall_progress: float
    streak: int
    xp: int
    level: int
    total_study_minutes: int
    quizzes_taken: int
    avg_quiz_score: Optional[float] = None
    perfect_quizzes: int
    flashcards_reviewed: int
    tasks_completed: int
    quiz_scores_over_time: List[dict] = []
    study_minutes_over_time: List[dict] = []
    subject_performance: List[SubjectPerformance] = []
    topic_performance: List[TopicPerformance] = []
    accuracy_over_time: List[dict] = []
    improvement: float = 0.0

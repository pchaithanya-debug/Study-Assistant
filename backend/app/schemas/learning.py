from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class QuizGenerateIn(BaseModel):
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    document_id: Optional[int] = None
    source: str = "subject"  # subject|topic|document|exam|adaptive
    question_count: int = 5
    difficulty: str = "Medium"
    question_type: str = "MCQ"
    duration_minutes: int = 10
    topics: Optional[List[str]] = None


class QuestionOut(BaseModel):
    id: int
    text: str
    question_type: str
    difficulty: str
    options: List[str]
    topic: str
    marks: int
    explanation: Optional[str] = None

    model_config = {"from_attributes": True}


class QuizOut(BaseModel):
    id: int
    title: str
    difficulty: str
    question_type: str
    duration_minutes: int
    source: str
    status: str
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    document_id: Optional[int] = None
    created_at: datetime
    questions: List[QuestionOut] = []

    model_config = {"from_attributes": True}


class AnswerIn(BaseModel):
    question_id: int
    answer: str = ""


class QuizSubmitIn(BaseModel):
    answers: List[AnswerIn]
    time_taken_seconds: int = 0


class AnswerResultOut(BaseModel):
    question_id: int
    question: str = ""
    user_answer: str
    correct_answer: str
    is_correct: bool
    topic: str
    explanation: str


class QuizAttemptOut(BaseModel):
    id: int
    quiz_id: int
    score: float
    total: int
    correct: int
    incorrect: int
    percentage: float
    time_taken_seconds: int
    status: str
    created_at: datetime
    results: List[AnswerResultOut] = []

    model_config = {"from_attributes": True}


class QuizListOut(BaseModel):
    id: int
    title: str
    difficulty: str
    source: str
    question_count: int
    best_score: Optional[float] = None
    attempts: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ExamGenerateIn(BaseModel):
    subject_id: int
    topics: Optional[List[str]] = None
    question_count: int = 10
    duration_minutes: int = 15
    difficulty: str = "Medium"


class FlashcardOut(BaseModel):
    id: int
    question: str
    answer: str
    source: str
    difficulty: str
    interval_days: int
    review_count: int
    next_review_at: Optional[datetime] = None
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    subject_name: Optional[str] = None

    model_config = {"from_attributes": True}


class FlashcardGenerateIn(BaseModel):
    document_id: Optional[int] = None
    topic_id: Optional[int] = None
    subject_id: Optional[int] = None
    count: int = 10
    source: str = "topic"


class FlashcardReviewIn(BaseModel):
    rating: str = "good"  # again|hard|good|easy


class PlanGenerateIn(BaseModel):
    title: str = "My Study Plan"
    days: int = 7
    daily_minutes: Optional[int] = None


class StudyTaskOut(BaseModel):
    id: int
    title: str
    subject_id: Optional[int] = None
    subject_name: str
    topic: str
    date: str
    start_time: str
    duration_minutes: int
    priority: int
    status: str
    task_type: str

    model_config = {"from_attributes": True}


class StudyPlanOut(BaseModel):
    id: int
    title: str
    start_date: str
    end_date: str
    status: str
    created_at: datetime
    tasks: List[StudyTaskOut] = []

    model_config = {"from_attributes": True}


class TaskPatchIn(BaseModel):
    status: Optional[str] = None
    date: Optional[str] = None
    duration_minutes: Optional[int] = None
    priority: Optional[int] = None


class StudySessionIn(BaseModel):
    subject_id: Optional[int] = None
    subject_name: str = ""
    topic: str = ""
    mode: str = "pomodoro"
    duration_minutes: int = 25


class StudySessionOut(BaseModel):
    id: int
    subject_id: Optional[int] = None
    subject_name: str
    topic: str
    mode: str
    duration_minutes: int
    completed: bool
    created_at: datetime

    model_config = {"from_attributes": True}

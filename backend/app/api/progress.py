from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import AnalyticsOut, DashboardOut, TopicPerformance, SubjectPerformance
from ..services.analytics_service import analytics as build_analytics, dashboard as build_dashboard
from .deps import get_current_user

router = APIRouter(prefix="/api", tags=["progress"])


@router.get("/progress", response_model=AnalyticsOut)
def progress_endpoint(db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    data = build_analytics(db, user)
    return AnalyticsOut(
        overall_progress=data["overall_progress"],
        streak=data["streak"],
        xp=data["xp"],
        level=data["level"],
        total_study_minutes=data["total_study_minutes"],
        quizzes_taken=data["quizzes_taken"],
        avg_quiz_score=data["avg_quiz_score"],
        perfect_quizzes=data["perfect_quizzes"],
        flashcards_reviewed=data["flashcards_reviewed"],
        tasks_completed=data["tasks_completed"],
        quiz_scores_over_time=data["quiz_scores_over_time"],
        study_minutes_over_time=data["study_minutes_over_time"],
        subject_performance=[SubjectPerformance(**s) for s in data["subject_performance"]],
        topic_performance=[TopicPerformance(**t) for t in data["topic_performance"]],
        accuracy_over_time=data["accuracy_over_time"],
        improvement=data["improvement"],
    )


@router.get("/analytics", response_model=AnalyticsOut)
def analytics_endpoint(db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    return progress_endpoint(db, user)


@router.get("/weak-topics", response_model=list[dict])
def weak_topics_endpoint(db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    from ..analytics.weakness import analyze_weaknesses
    return analyze_weaknesses(db, user.id)

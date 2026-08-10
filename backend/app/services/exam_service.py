from sqlalchemy.orm import Session

from ..models import User, Subject
from .quiz_service import generate_quiz


def create_exam(db: Session, user: User, subject_id: int, topics: list[str] | None,
                question_count: int, duration_minutes: int, difficulty: str):
    subj = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == user.id).first()
    if not subj:
        raise ValueError("Subject not found")
    quiz = generate_quiz(
        db, user,
        subject_id=subject_id,
        source="exam",
        question_count=question_count,
        difficulty=difficulty,
        duration_minutes=duration_minutes,
        topics=topics,
        title=f"Exam: {subj.name}",
    )
    return quiz

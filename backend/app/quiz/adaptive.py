"""Adaptive quiz logic driven by the user's real history."""
from sqlalchemy.orm import Session

from ..models import QuizAttempt, Question, Quiz


DIFFICULTIES = ["Easy", "Medium", "Hard"]


def next_difficulty(previous_percentage: float | None, current: str = "Medium") -> str:
    if previous_percentage is None:
        return current
    idx = DIFFICULTIES.index(current) if current in DIFFICULTIES else 1
    if previous_percentage >= 75:
        return DIFFICULTIES[min(idx + 1, 2)]
    if previous_percentage < 50:
        return DIFFICULTIES[max(idx - 1, 0)]
    return current


def adjust_difficulty(db: Session, user_id: int, topic: str | None = None, base: str = "Medium") -> str:
    """Pick difficulty based on the user's most recent relevant quiz performance."""
    query = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user_id)
        .order_by(QuizAttempt.created_at.desc())
    )
    if topic:
        # prefer attempts containing this topic
        for attempt in query.limit(10):
            topics = {a.topic for a in attempt.answers if a.topic}
            if topic.lower() in {t.lower() for t in topics}:
                return next_difficulty(attempt.percentage, base)
    last = query.first()
    if last:
        return next_difficulty(last.percentage, base)
    return base


def pick_weak_topics(db: Session, user_id: int, subject_id: int | None = None, limit: int = 3) -> list[str]:
    from ..analytics.weakness import analyze_weaknesses
    weak = [t["topic"] for t in analyze_weaknesses(db, user_id) if t["status"] == "Weak"]
    if subject_id:
        from ..models import Quiz, QuizAttempt
        subj_topics = set()
        quizzes = db.query(Quiz).filter(Quiz.subject_id == subject_id).all()
        qids = {q.id for q in quizzes}
        attempts = db.query(QuizAttempt).filter(
            QuizAttempt.user_id == user_id, QuizAttempt.quiz_id.in_(qids)
        ).all() if qids else []
        for a in attempts:
            for ans in a.answers:
                if ans.topic:
                    subj_topics.add(ans.topic)
        if subj_topics:
            weak = [t for t in weak if t in subj_topics] or list(subj_topics)[:limit]
    return weak[:limit]

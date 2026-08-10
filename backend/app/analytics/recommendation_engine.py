"""Personalized recommendation engine (per-user)."""
from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..models import (
    User, UserProfile, QuizAttempt, Flashcard, StudyTask, StudyPlan, Subject,
    DailyChallenge, Recommendation, Document,
)
from .weakness import analyze_weaknesses


def build_recommendations(db: Session, user: User, save: bool = True) -> list[dict]:
    recs: list[dict] = []
    today = date.today().isoformat()
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()

    weak = [t for t in analyze_weaknesses(db, user.id) if t["status"] == "Weak"]

    # 1. Weak topic review
    for w in weak[:3]:
        recs.append(
            {
                "title": f"Review {w['topic']}",
                "message": f"Your accuracy in {w['topic']} is {w['accuracy']:.0f}%. Practice it now.",
                "category": "weak_topic",
                "priority": 1,
                "link": "/tutor",
            }
        )

    # 2. Quiz suggestion
    last_quiz = (
        db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.desc()).first()
    )
    if weak:
        recs.append(
            {
                "title": "Take a quiz on your weak topics",
                "message": "Reinforce weak areas with a short quiz.",
                "category": "quiz",
                "priority": 2,
                "link": "/quizzes",
            }
        )
    elif last_quiz is None:
        recs.append(
            {
                "title": "Take your first quiz",
                "message": "Generate a quiz from your subjects to establish a baseline.",
                "category": "quiz",
                "priority": 2,
                "link": "/quizzes",
            }
        )

    # 3. Due flashcards
    due = db.query(Flashcard).filter(
        Flashcard.user_id == user.id,
        Flashcard.next_review_at.is_(None) | (Flashcard.next_review_at <= _now_naive()),
    ).count()
    if due:
        recs.append(
            {
                "title": f"{due} flashcards due for review",
                "message": "Spaced repetition keeps memory strong. Review them now.",
                "category": "flashcard",
                "priority": 2,
                "link": "/flashcards",
            }
        )

    # 4. Pending tasks today
    pending_today = (
        db.query(StudyTask)
        .filter(StudyTask.user_id == user.id, StudyTask.status == "pending", StudyTask.date <= today)
        .order_by(StudyTask.priority.asc())
        .all()
    )
    for t in pending_today[:2]:
        recs.append(
            {
                "title": f"Complete: {t.title}",
                "message": f"This {t.task_type} task for {t.subject_name} is still pending.",
                "category": "task",
                "priority": 1,
                "link": "/planner",
            }
        )

    # 5. Exam approaching -> revision
    if profile and profile.exam_date:
        try:
            exam = date.fromisoformat(profile.exam_date)
            days_left = (exam - date.today()).days
            if 0 <= days_left <= 14:
                recs.append(
                    {
                        "title": f"Exam in {days_left} day{'s' if days_left != 1 else ''}",
                        "message": "Increase revision and timed exam practice.",
                        "category": "exam",
                        "priority": 1,
                        "link": "/exam",
                    }
                )
        except ValueError:
            pass

    # 6. No documents uploaded
    doc_count = db.query(Document).filter(Document.user_id == user.id).count()
    if doc_count == 0:
        recs.append(
            {
                "title": "Upload study material",
                "message": "Upload PDFs or notes so I can answer questions from your documents.",
                "category": "general",
                "priority": 3,
                "link": "/documents",
            }
        )

    # 7. Streak encouragement
    if user.streak and user.streak > 0 and user.streak % 7 == 0:
        recs.append(
            {
                "title": f"{user.streak}-day streak!",
                "message": "Outstanding consistency. Keep the streak alive today.",
                "category": "streak",
                "priority": 3,
                "link": "/dashboard",
            }
        )

    recs = recs[:6]

    if save:
        db.query(Recommendation).filter(Recommendation.user_id == user.id).delete()
        for r in recs:
            db.add(
                Recommendation(
                    user_id=user.id,
                    title=r["title"],
                    message=r["message"],
                    category=r["category"],
                    priority=r["priority"],
                    link=r["link"],
                )
            )
        db.commit()
    return recs


def _now_naive():
    from datetime import datetime
    return datetime.utcnow()


def generate_daily_challenge(db: Session, user: User, force: bool = False) -> DailyChallenge | None:
    today = date.today().isoformat()
    existing = (
        db.query(DailyChallenge)
        .filter(DailyChallenge.user_id == user.id, DailyChallenge.date == today)
        .first()
    )
    if existing and not force:
        return existing

    weak = [t for t in analyze_weaknesses(db, user.id) if t["status"] == "Weak"]
    if weak:
        topic = weak[0]
        subject = topic["subject"] or "General"
    else:
        subject = db.query(Subject).filter(Subject.user_id == user.id).first()
        topic = {"topic": "General"}
        subject = subject.name if subject else "General"

    if existing and force:
        existing.subject = subject if isinstance(subject, str) else topic["subject"] or "General"
        existing.topic = topic["topic"]
        existing.title = "Daily Challenge"
        existing.status = "pending"
        db.add(existing)
        db.commit()
        return existing

    ch = DailyChallenge(
        user_id=user.id,
        date=today,
        subject=subject if isinstance(subject, str) else subject.name,
        topic=topic["topic"],
        title="Daily Challenge",
        question_count=5,
        duration_minutes=10,
        xp_reward=50,
    )
    db.add(ch)
    db.commit()
    db.refresh(ch)
    return ch

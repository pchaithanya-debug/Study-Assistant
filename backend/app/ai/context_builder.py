"""Builds a compact, personalized AI context for a user.

Only the RELEVANT slice of a user's data is included -- never the full history.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    User, UserProfile, Subject, Topic, QuizAttempt, Message,
    StudyTask, Conversation,
)


def build_tutor_context(
    db: Session,
    user: User,
    question: str,
    subject_id: Optional[int] = None,
    history_limit: int = 4,
    conversation_id: Optional[int] = None,
) -> dict:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    topic_perf = analyze_topic_performance(db, user.id)

    weak = [t["topic"] for t in topic_perf if t["status"] == "Weak"][:6]
    strong = [t["topic"] for t in topic_perf if t["status"] == "Strong"][:4]

    recent_quiz = _recent_quiz_summary(db, user.id)

    subject_names = [s.name for s in subjects]

    history = ""
    if conversation_id:
        conv = db.query(Conversation).filter(
            Conversation.id == conversation_id, Conversation.user_id == user.id
        ).first()
        if conv:
            msgs = (
                db.query(Message)
                .filter(Message.conversation_id == conv.id)
                .order_by(Message.id.desc())
                .limit(history_limit * 2)
                .all()
            )
            lines = []
            for m in reversed(msgs):
                snippet = m.content if len(m.content) <= 200 else m.content[:200] + "..."
                lines.append(f"{m.role}: {snippet}")
            history = "\n".join(lines[-history_limit * 2:])

    focus_topics = None
    if subject_id:
        focus_topics = [
            t.name for t in db.query(Topic).filter(
                Topic.subject_id == subject_id, Topic.user_id == user.id
            ).all()
        ]

    return {
        "name": user.full_name or profile.name if profile else user.full_name,
        "education_level": profile.education_level if profile else "",
        "learning_style": profile.learning_style if profile else "Visual",
        "target_score": profile.target_score if profile else 0,
        "exam_date": profile.exam_date if profile else "",
        "subjects": ", ".join(subject_names) or "not set",
        "weak_topics": ", ".join(weak) or "none detected yet",
        "strong_topics": ", ".join(strong) or "none detected yet",
        "recent_quiz": recent_quiz,
        "history": history or "(new conversation)",
        "focus_topics": focus_topics,
    }


def build_plan_context(db: Session, user: User) -> dict:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    topic_perf = analyze_topic_performance(db, user.id)
    weak = [t["topic"] for t in topic_perf if t["status"] == "Weak"]
    strong = [t["topic"] for t in topic_perf if t["status"] == "Strong"]
    return {
        "profile": {
            "education_level": profile.education_level if profile else "",
            "target_score": profile.target_score if profile else 0,
            "exam_date": profile.exam_date if profile else "",
        },
        "subjects": [
            {"name": s.name, "skill_level": s.skill_level}
            for s in db.query(Subject).filter(Subject.user_id == user.id).all()
        ],
        "weak_topics": weak,
        "strong_topics": strong,
    }


def analyze_topic_performance(db: Session, user_id: int) -> list[dict]:
    """Aggregate per-topic accuracy from quiz answers."""
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user_id)
        .order_by(QuizAttempt.created_at.asc())
        .all()
    )
    agg: dict[str, dict] = {}
    for a in attempts:
        for ans in a.answers:
            topic = (ans.topic or "").strip() or "General"
            entry = agg.setdefault(
                topic.lower(),
                {"topic": topic, "attempts": 0, "correct": 0, "last_percentage": None},
            )
            entry["attempts"] += 1
            if ans.is_correct:
                entry["correct"] += 1
            entry["last_percentage"] = a.percentage
    results = []
    for entry in agg.values():
        acc = entry["correct"] / entry["attempts"] if entry["attempts"] else 0
        if acc >= 0.75 and entry["attempts"] >= 2:
            status = "Strong"
        elif acc >= 0.5 and entry["attempts"] >= 2:
            status = "Average"
        else:
            status = "Weak"
        results.append(
            {
                "topic": entry["topic"],
                "subject": "",
                "attempts": entry["attempts"],
                "correct": entry["correct"],
                "accuracy": round(acc * 100, 1),
                "status": status,
                "last_percentage": entry["last_percentage"],
            }
        )
    results.sort(key=lambda r: r["accuracy"])
    return results


def _recent_quiz_summary(db: Session, user_id: int) -> str:
    attempt = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user_id)
        .order_by(QuizAttempt.created_at.desc())
        .first()
    )
    if not attempt:
        return "no quizzes taken yet"
    quiz = attempt.quiz
    return (
        f"last quiz \"{quiz.title if quiz else 'Quiz'}\": "
        f"{attempt.correct}/{attempt.total} correct ({attempt.percentage:.0f}%)"
    )


def upcoming_tasks(db: Session, user_id: int, days: int = 3) -> list[StudyTask]:
    today = datetime.now(timezone.utc).date().isoformat()
    from datetime import timedelta
    end = (datetime.now(timezone.utc).date() + timedelta(days=days)).isoformat()
    return (
        db.query(StudyTask)
        .filter(
            StudyTask.user_id == user_id,
            StudyTask.status == "pending",
            StudyTask.date >= today,
            StudyTask.date <= end,
        )
        .order_by(StudyTask.date.asc(), StudyTask.priority.asc())
        .all()
    )

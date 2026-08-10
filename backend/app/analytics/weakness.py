"""User-specific weakness detection and topic mastery."""
from sqlalchemy.orm import Session

from ..models import QuizAttempt, QuizAnswer, Question, Subject, Topic


def analyze_weaknesses(db: Session, user_id: int) -> list[dict]:
    """Return topics with status and mastery, weakest first."""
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
            key = topic.lower()
            entry = agg.setdefault(
                key,
                {
                    "topic": topic,
                    "subject": "",
                    "attempts": 0,
                    "correct": 0,
                    "recent": [],
                },
            )
            entry["attempts"] += 1
            if ans.is_correct:
                entry["correct"] += 1
            entry["recent"].append(ans.is_correct)

    results = []
    for key, entry in agg.items():
        acc = entry["correct"] / entry["attempts"] if entry["attempts"] else 0
        recent = entry["recent"][-5:]
        recent_acc = sum(recent) / len(recent) if recent else acc
        combined = 0.6 * acc + 0.4 * recent_acc
        if combined >= 0.75 and entry["attempts"] >= 2:
            status = "Strong"
        elif combined >= 0.5 and entry["attempts"] >= 2:
            status = "Average"
        else:
            status = "Weak"
        mastery = round(max(0.0, min(1.0, combined)) * 100, 1)
        results.append(
            {
                "topic": entry["topic"],
                "subject": entry["subject"],
                "attempts": entry["attempts"],
                "correct": entry["correct"],
                "accuracy": round(acc * 100, 1),
                "mastery": mastery,
                "status": status,
            }
        )
    results.sort(key=lambda r: r["mastery"])
    return results


def update_topic_mastery(db: Session, user_id: int):
    """Write mastery values back to the topics table."""
    from ..ai.context_builder import analyze_topic_performance
    perf = analyze_topic_performance(db, user_id)
    for p in perf:
        topic = db.query(Topic).filter(
            Topic.user_id == user_id, Topic.name.ilike(p["topic"])
        ).first()
        if topic:
            topic.mastery = p["accuracy"]
    db.commit()


def weakest_topics(db: Session, user_id: int, limit: int = 5) -> list[str]:
    return [t["topic"] for t in analyze_weaknesses(db, user_id) if t["status"] == "Weak"][:limit]

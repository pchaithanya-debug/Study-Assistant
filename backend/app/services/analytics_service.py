"""Dashboard + analytics aggregation (strictly per-user)."""
from datetime import date, datetime, timezone, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import (
    User, UserProfile, Subject, Topic, QuizAttempt, Flashcard, StudyTask,
    StudySession, Notification, Document, Conversation, Achievement, UserAchievement,
)
from ..ai.context_builder import analyze_topic_performance
from ..analytics.weakness import analyze_weaknesses
from ..analytics.recommendation_engine import build_recommendations, generate_daily_challenge
from ..services.flashcard_service import due_count
from ..services.gamification_service import level_for_xp, xp_to_next_level


def dashboard(db: Session, user: User) -> dict:
    today = date.today().isoformat()
    hour = datetime.now().hour
    greeting = _greeting(hour, user.full_name)

    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    quizzes_taken = db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id).count()
    avg = _avg_quiz_score(db, user.id)
    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).all()
    total_study_minutes = sum(s.duration_minutes or 0 for s in sessions if s.completed) + sum(
        s.duration_minutes or 0 for s in sessions
    )
    week_minutes = _week_study_minutes(db, user.id)

    attempts = (
        db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.desc()).all()
    )
    weakest = _weakest(db, user.id)
    strongest = _strongest(db, user.id, attempts)

    tasks_today = (
        db.query(StudyTask)
        .filter(StudyTask.user_id == user.id, StudyTask.date == today)
        .order_by(StudyTask.priority.asc())
        .all()
    )

    recent = _recent_activity(db, user.id, attempts)

    recs = build_recommendations(db, user)
    challenge = generate_daily_challenge(db, user)

    achievements = (
        db.query(Achievement, UserAchievement.unlocked_at)
        .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
        .filter(UserAchievement.user_id == user.id)
        .order_by(UserAchievement.unlocked_at.desc())
        .limit(4)
        .all()
    )
    ach_out = [
        {
            "code": a.code, "title": a.title, "description": a.description,
            "icon": a.icon, "xp_reward": a.xp_reward, "unlocked_at": ua,
        }
        for a, ua in achievements
    ]

    mastery = []
    for s in subjects:
        topics = db.query(Topic).filter(Topic.subject_id == s.id).all()
        avg_m = (sum(t.mastery for t in topics) / len(topics)) if topics else 0
        mastery.append({"subject": s.name, "mastery": round(avg_m, 1), "skill_level": s.skill_level})

    recent_attempt = attempts[0] if attempts else None

    return {
        "greeting": greeting,
        "overall_progress": _overall_progress(db, user.id),
        "streak": user.streak,
        "xp": user.xp,
        "level": level_for_xp(user.xp),
        "xp_to_next_level": xp_to_next_level(user.xp),
        "total_study_minutes": total_study_minutes,
        "week_study_minutes": week_minutes,
        "quizzes_taken": quizzes_taken,
        "avg_quiz_score": avg,
        "strongest_subject": strongest,
        "weakest_topic": weakest,
        "today_minutes_planned": sum(t.duration_minutes or 0 for t in tasks_today if t.status == "pending"),
        "today_tasks": [
            {"id": t.id, "title": t.title, "subject": t.subject_name, "status": t.status,
             "priority": t.priority, "task_type": t.task_type, "duration_minutes": t.duration_minutes}
            for t in tasks_today
        ],
        "recent_activity": recent,
        "recommendations": recs,
        "achievements": ach_out,
        "challenge": _challenge_out(challenge),
        "due_flashcards": due_count(db, user),
        "subject_mastery": mastery,
        "recent_quiz_score": recent_attempt.percentage if recent_attempt else None,
    }


def _greeting(hour: int, name: str) -> str:
    part = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    return f"{part}, {name or 'student'}"


def _avg_quiz_score(db: Session, user_id: int) -> float | None:
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).all()
    if not attempts:
        return None
    return round(sum(a.percentage for a in attempts) / len(attempts), 1)


def _weakest(db: Session, user_id: int) -> str | None:
    weak = [t for t in analyze_weaknesses(db, user_id) if t["status"] == "Weak"]
    return weak[0]["topic"] if weak else None


def _strongest(db: Session, user_id: int, attempts) -> str | None:
    # strongest subject by topic mastery
    subject_scores = {}
    for s in db.query(Subject).filter(Subject.user_id == user_id).all():
        topics = db.query(Topic).filter(Topic.subject_id == s.id).all()
        if topics:
            subject_scores[s.name] = sum(t.mastery for t in topics) / len(topics)
    if subject_scores:
        return max(subject_scores, key=subject_scores.get)
    # fallback: most quiz attempts per subject
    counts = {}
    for a in attempts:
        if a.quiz and a.quiz.subject and a.quiz.subject.name:
            counts[a.quiz.subject.name] = counts.get(a.quiz.subject.name, 0) + 1
    return max(counts, key=counts.get) if counts else None


def _overall_progress(db: Session, user_id: int) -> float:
    weights = []
    quizzes = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).all()
    if quizzes:
        weights.append(0.5 * sum(a.percentage for a in quizzes) / len(quizzes))
    sessions = db.query(StudySession).filter(StudySession.user_id == user_id).all()
    target = 120
    if sessions:
        total = sum(s.duration_minutes or 0 for s in sessions)
        weights.append(min(100, total / target * 20))
    tasks = db.query(StudyTask).filter(StudyTask.user_id == user_id).count()
    if tasks:
        done = db.query(StudyTask).filter(StudyTask.user_id == user_id, StudyTask.status == "completed").count()
        weights.append(100 * done / tasks)
    topics = db.query(Topic).filter(Topic.user_id == user_id).all()
    if topics:
        weights.append(sum(t.mastery for t in topics) / len(topics))
    if not weights:
        return 0.0
    return round(sum(weights) / len(weights), 1)


def _week_study_minutes(db: Session, user_id: int) -> int:
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id, StudySession.start_time >= week_ago)
        .all()
    )
    return sum(s.duration_minutes or 0 for s in sessions)


def _recent_activity(db: Session, user_id: int, attempts) -> list[dict]:
    activity = []
    for a in attempts[:5]:
        activity.append({
            "type": "quiz",
            "title": f"Completed \"{a.quiz.title if a.quiz else 'Quiz'}\"",
            "detail": f"Score {a.percentage:.0f}%",
            "time": a.created_at,
            "link": "/quizzes",
        })
    docs = db.query(Document).filter(Document.user_id == user_id).order_by(Document.created_at.desc()).limit(5).all()
    for d in docs:
        activity.append({
            "type": "document",
            "title": f"Uploaded \"{d.original_name}\"",
            "detail": d.status,
            "time": d.created_at,
            "link": "/documents",
        })
    sessions = db.query(StudySession).filter(StudySession.user_id == user_id).order_by(StudySession.start_time.desc()).limit(5).all()
    for s in sessions:
        activity.append({
            "type": "study",
            "title": f"Studied {s.topic or s.subject_name or 'General'}",
            "detail": f"{s.duration_minutes} min",
            "time": s.start_time,
            "link": "/timer",
        })
    convs = db.query(Conversation).filter(Conversation.user_id == user_id).order_by(Conversation.updated_at.desc()).limit(5).all()
    for c in convs:
        activity.append({
            "type": "tutor",
            "title": f"Chatted about \"{c.title}\"",
            "detail": "",
            "time": c.updated_at,
            "link": "/tutor",
        })
    activity.sort(key=lambda x: x["time"], reverse=True)
    return activity[:8]


def _challenge_out(challenge) -> dict | None:
    if not challenge:
        return None
    return {
        "id": challenge.id,
        "date": challenge.date,
        "subject": challenge.subject,
        "topic": challenge.topic,
        "title": challenge.title,
        "question_count": challenge.question_count,
        "duration_minutes": challenge.duration_minutes,
        "xp_reward": challenge.xp_reward,
        "status": challenge.status,
    }


def analytics(db: Session, user: User) -> dict:
    attempts = (
        db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.asc()).all()
    )
    quiz_scores = [
        {"date": a.created_at.isoformat(), "score": a.percentage}
        for a in attempts
    ]
    sessions = (
        db.query(StudySession).filter(StudySession.user_id == user.id)
        .order_by(StudySession.start_time.asc()).all()
    )
    study_by_day: dict[str, int] = {}
    for s in sessions:
        day = s.start_time.date().isoformat()
        study_by_day[day] = study_by_day.get(day, 0) + (s.duration_minutes or 0)
    study_over_time = [{"date": d, "minutes": m} for d, m in study_by_day.items()]

    accuracy_over_time = [
        {"date": a.created_at.isoformat(), "accuracy": a.percentage}
        for a in attempts
    ]

    # subject performance from topic mastery + quiz attempts
    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    subject_perf = []
    for s in subjects:
        topics = db.query(Topic).filter(Topic.subject_id == s.id).all()
        mastery = (sum(t.mastery for t in topics) / len(topics)) if topics else 0
        subj_attempts = [
            a for a in attempts if a.quiz and a.quiz.subject_id == s.id
        ]
        avg_acc = (sum(a.percentage for a in subj_attempts) / len(subj_attempts)) if subj_attempts else 0
        subject_perf.append({
            "subject": s.name,
            "topic_count": len(topics),
            "quizzes_taken": len(subj_attempts),
            "avg_accuracy": round(avg_acc, 1),
            "mastery": round(mastery, 1),
            "status": _status_for(avg_acc),
        })

    topic_perf = analyze_topic_performance(db, user.id)

    perfect = sum(1 for a in attempts if a.percentage >= 99.5)
    flashcards_reviewed = db.query(Flashcard).filter(Flashcard.user_id == user.id).count()
    tasks_done = db.query(StudyTask).filter(
        StudyTask.user_id == user.id, StudyTask.status == "completed"
    ).count()
    total_minutes = sum(s.duration_minutes or 0 for s in sessions)

    improvement = 0.0
    if len(attempts) >= 2:
        first = sum(a.percentage for a in attempts[: max(1, len(attempts) // 2)]) / max(1, len(attempts) // 2)
        last = sum(a.percentage for a in attempts[max(1, len(attempts) // 2):]) / max(1, len(attempts) - len(attempts) // 2)
        improvement = round(last - first, 1)

    return {
        "overall_progress": _overall_progress(db, user.id),
        "streak": user.streak,
        "xp": user.xp,
        "level": level_for_xp(user.xp),
        "total_study_minutes": total_minutes,
        "quizzes_taken": len(attempts),
        "avg_quiz_score": _avg_quiz_score(db, user.id),
        "perfect_quizzes": perfect,
        "flashcards_reviewed": flashcards_reviewed,
        "tasks_completed": tasks_done,
        "quiz_scores_over_time": quiz_scores,
        "study_minutes_over_time": study_over_time,
        "subject_performance": subject_perf,
        "topic_performance": topic_perf,
        "accuracy_over_time": accuracy_over_time,
        "improvement": improvement,
    }


def _status_for(acc: float) -> str:
    if acc >= 75:
        return "Strong"
    if acc >= 50:
        return "Average"
    return "Needs work"


def add_study_session(db: Session, user: User, subject_id: int | None, subject_name: str,
                      topic: str, mode: str, duration_minutes: int) -> dict:
    from .gamification_service import add_xp, check_and_unlock, update_streak
    session = StudySession(
        user_id=user.id,
        subject_id=subject_id,
        subject_name=subject_name,
        topic=topic,
        mode=mode,
        duration_minutes=duration_minutes,
        completed=True,
    )
    db.add(session)
    add_xp(db, user, max(5, duration_minutes // 5), "study")
    update_streak(db, user)
    check_and_unlock(db, user)
    db.commit()
    db.refresh(session)
    return {
        "id": session.id,
        "subject_id": session.subject_id,
        "subject_name": session.subject_name,
        "topic": session.topic,
        "mode": session.mode,
        "duration_minutes": session.duration_minutes,
        "completed": session.completed,
        "created_at": session.start_time,
    }

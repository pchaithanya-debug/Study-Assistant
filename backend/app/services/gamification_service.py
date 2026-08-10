"""XP, levels, streaks and achievements -- all strictly per-user."""
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from ..models import Achievement, UserAchievement, Notification, User

LEVEL_STEP = 100


def level_for_xp(xp: int) -> int:
    return xp // LEVEL_STEP + 1


def xp_to_next_level(xp: int) -> int:
    next_level_xp = level_for_xp(xp) * LEVEL_STEP
    return next_level_xp - xp


def add_xp(db: Session, user: User, amount: int, source: str = "activity") -> int:
    """Award XP and return the new total. Notifies on level-up."""
    before_level = level_for_xp(user.xp)
    user.xp += amount
    after_level = level_for_xp(user.xp)
    db.add(user)
    if after_level > before_level:
        notify(
            db, user.id,
            f"Level Up! You reached Level {after_level}",
            f"You earned {amount} XP and advanced to level {after_level}.",
            "achievement",
        )
    return user.xp


def update_streak(db: Session, user: User) -> int:
    today = date.today().isoformat()
    if user.last_active_date == today:
        return user.streak
    from datetime import timedelta

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if user.last_active_date == yesterday:
        user.streak += 1
        if user.streak in (3, 7, 14, 30):
            notify(
                db, user.id,
                f"{user.streak}-Day Study Streak!",
                f"You've studied {user.streak} days in a row. Keep going!",
                "streak",
            )
    else:
        user.streak = 1
    user.last_active_date = today
    db.add(user)
    return user.streak


def notify(db: Session, user_id: int, title: str, message: str,
           ntype: str = "info", link: str = ""):
    db.add(
        Notification(
            user_id=user_id,
            title=title,
            message=message,
            type=ntype,
            link=link,
        )
    )


ACHIEVEMENT_DEFS = [
    ("first_quiz", "First Quiz", "Complete your first quiz.", "target", 25),
    ("quiz_10", "Quiz Enthusiast", "Complete 10 quizzes.", "clipboard-list", 50),
    ("quiz_100", "Quiz Machine", "Complete 100 quizzes.", "zap", 200),
    ("questions_100", "100 Questions Solved", "Answer 100 quiz questions.", "help-circle", 75),
    ("perfect_quiz", "Perfect Quiz", "Score 100% on a quiz.", "award", 100),
    ("doc_1", "First Document", "Upload your first study document.", "file-text", 15),
    ("doc_10", "Document Collector", "Upload 10 documents.", "folder", 50),
    ("streak_3", "3-Day Streak", "Study 3 days in a row.", "flame", 30),
    ("streak_7", "7-Day Streak", "Study 7 days in a row.", "flame", 100),
    ("flashcards_50", "Flashcard Master", "Review 50 flashcards.", "layers", 60),
    ("task_10", "Task Achiever", "Complete 10 study tasks.", "check-circle", 40),
    ("study_60", "Study Marathon", "Study for 60 minutes in a single session.", "clock", 50),
    ("topic_master", "Topic Master", "Reach 80% mastery on a topic.", "medal", 150),
    ("plan_1", "Planner", "Generate your first study plan.", "calendar", 20),
    ("level_5", "Level 5", "Reach Level 5.", "trending-up", 80),
]


def ensure_achievement_defs(db: Session):
    for code, title, desc, icon, xp in ACHIEVEMENT_DEFS:
        if not db.query(Achievement).filter(Achievement.code == code).first():
            db.add(
                Achievement(code=code, title=title, description=desc, icon=icon, xp_reward=xp)
            )
    db.commit()


def check_and_unlock(db: Session, user: User) -> list[Achievement]:
    """Evaluate all achievement conditions for a user and unlock new ones."""
    defs = db.query(Achievement).all()
    unlocked = {
        ua.achievement.code
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == user.id).all()
    }
    new_unlocks = []
    for a in defs:
        if a.code in unlocked:
            continue
        if _condition_met(db, user, a.code):
            db.add(UserAchievement(user_id=user.id, achievement_id=a.id))
            user.xp += a.xp_reward
            new_unlocks.append(a)
    if new_unlocks:
        db.add(user)
        for a in new_unlocks:
            notify(
                db, user.id,
                f"Achievement Unlocked: {a.title}",
                a.description,
                "achievement",
                "/achievements",
            )
    return new_unlocks


def _condition_met(db: Session, user: User, code: str) -> bool:
    from ..models import QuizAttempt, Document, FlashcardReview, StudyTask, StudySession, Topic

    def count_q(attr):
        return db.query(attr).filter(attr == user.id).count()

    def sum_q(col):
        from sqlalchemy import func
        return db.query(func.coalesce(func.sum(col), 0)).filter(col == user.id).scalar() or 0

    if code == "first_quiz":
        return count_q(QuizAttempt.user_id) >= 1
    if code == "quiz_10":
        return count_q(QuizAttempt.user_id) >= 10
    if code == "quiz_100":
        return count_q(QuizAttempt.user_id) >= 100
    if code == "questions_100":
        total = 0
        for a in db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id).all():
            total += a.total
        return total >= 100
    if code == "perfect_quiz":
        return (
            db.query(QuizAttempt)
            .filter(QuizAttempt.user_id == user.id, QuizAttempt.percentage >= 99.5)
            .first()
            is not None
        )
    if code == "doc_1":
        return count_q(Document.user_id) >= 1
    if code == "doc_10":
        return count_q(Document.user_id) >= 10
    if code == "streak_3":
        return user.streak >= 3
    if code == "streak_7":
        return user.streak >= 7
    if code == "flashcards_50":
        return count_q(FlashcardReview.user_id) >= 50
    if code == "task_10":
        return count_q(StudyTask.user_id) >= 10 or (
            db.query(StudyTask).filter(StudyTask.user_id == user.id, StudyTask.status == "completed").count() >= 10
        )
    if code == "study_60":
        return (
            db.query(StudySession)
            .filter(StudySession.user_id == user.id, StudySession.duration_minutes >= 60)
            .first()
            is not None
        )
    if code == "topic_master":
        return (
            db.query(Topic)
            .filter(Topic.user_id == user.id, Topic.mastery >= 80)
            .first()
            is not None
        )
    if code == "plan_1":
        from ..models import StudyPlan
        return db.query(StudyPlan).filter(StudyPlan.user_id == user.id).first() is not None
    if code == "level_5":
        return level_for_xp(user.xp) >= 5
    return False

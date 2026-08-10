"""Seed script: creates demo users with isolated sample data.

Usage: python -m app.seed
"""
import random
from datetime import date, timedelta

from .core.database import init_db, SessionLocal
from .models import (
    User, UserProfile, Subject, Topic, Quiz, Question, QuizAttempt, QuizAnswer,
    StudyPlan, StudyTask, Flashcard, Achievement, UserAchievement,
)
from .services.auth_service import register
from .services.gamification_service import ensure_achievement_defs


def _seed_user(db, email: str, name: str, education: str, subjects_data: list[dict],
               quiz_score: float, study_minutes: int, days_active: int) -> None:
    if db.query(User).filter(User.email == email).first():
        return
    user = register(db, email, "demo1234", name)
    profile = user.profile
    profile.name = name
    profile.education_level = education
    profile.learning_style = "Visual"
    profile.target_score = 85
    profile.exam_date = (date.today() + timedelta(days=40)).isoformat()
    profile.daily_study_minutes = 120
    user.full_name = name
    user.is_onboarded = True
    db.add(profile)
    db.add(user)

    for sd in subjects_data:
        subj = Subject(
            user_id=user.id, name=sd["name"],
            skill_level=sd["skill"], color=sd.get("color", "#6366f1"),
        )
        db.add(subj)
        db.flush()
        for tn in sd["topics"]:
            mastery = random.randint(30, 90) if tn in sd.get("weak", []) else random.randint(55, 95)
            db.add(Topic(user_id=user.id, subject_id=subj.id, name=tn, mastery=mastery))

    # quizzes + attempts
    for i, sd in enumerate(subjects_data[:2]):
        quiz = Quiz(
            user_id=user.id, subject_id=subj.id,
            title=f"{sd['name']} Practice {i+1}", difficulty="Medium",
            question_type="MCQ", duration_minutes=10, source="subject",
        )
        db.add(quiz)
        db.flush()
        for qi, qtext in enumerate([f"Sample question {i} about {sd['topics'][0] if sd['topics'] else sd['name']}"] * 5):
            db.add(Question(
                quiz_id=quiz.id, text=qtext, question_type="MCQ",
                options=["True", "False", "Both", "None"],
                correct_answer="True", explanation="Explanation.", topic=sd["topics"][0] if sd["topics"] else sd["name"],
            ))
        db.flush()
        q_ids = [q.id for q in quiz.questions]
        attempt = QuizAttempt(
            user_id=user.id, quiz_id=quiz.id,
            score=4, total=5, correct=4, incorrect=1,
            percentage=quiz_score, status="completed",
            created_at=__import__("datetime").datetime.utcnow() - timedelta(days=days_active - i),
        )
        db.add(attempt)
        db.flush()
        for idx, qid in enumerate(q_ids):
            db.add(QuizAnswer(
                attempt_id=attempt.id, question_id=qid,
                user_answer="True", is_correct=idx < 4, topic=sd["topics"][0] if sd["topics"] else sd["name"],
            ))

    # study plan
    plan = StudyPlan(
        user_id=user.id, title=f"{name}'s Plan",
        start_date=date.today().isoformat(),
        end_date=(date.today() + timedelta(days=6)).isoformat(),
    )
    db.add(plan)
    db.flush()
    for d in range(7):
        for slot in range(2):
            sd = subjects_data[d % len(subjects_data)]
            db.add(StudyTask(
                user_id=user.id, plan_id=plan.id,
                title=f"Study {sd['topics'][0] if sd['topics'] else sd['name']}",
                subject_name=sd["name"], topic=sd["topics"][0] if sd["topics"] else "",
                date=(date.today() + timedelta(days=d)).isoformat(),
                start_time=f"{9 + slot * 2:02d}:00", duration_minutes=30,
                priority=1, status="completed" if d < 2 else "pending",
                task_type="study",
            ))

    # flashcards
    for sd in subjects_data:
        for tn in sd["topics"][:3]:
            db.add(Flashcard(
                user_id=user.id, question=f"What is {tn}?",
                answer=f"Key concept of {tn}.",
                source="topic", difficulty="Medium",
                interval_days=2, review_count=1,
            ))

    # achievements for first demo user
    ensure_achievement_defs(db)
    if email.startswith("demo1"):
        for code in ["first_quiz", "doc_1", "streak_3"]:
            a = db.query(Achievement).filter(Achievement.code == code).first()
            if a:
                db.add(UserAchievement(user_id=user.id, achievement_id=a.id))
        user.xp = 240
    elif email.startswith("demo2"):
        for code in ["first_quiz", "perfect_quiz"]:
            a = db.query(Achievement).filter(Achievement.code == code).first()
            if a:
                db.add(UserAchievement(user_id=user.id, achievement_id=a.id))
        user.xp = 90

    user.streak = days_active
    user.last_active_date = date.today().isoformat()
    db.commit()
    print(f"Seeded {email}")


def seed():
    init_db()
    with SessionLocal() as db:
        ensure_achievement_defs(db)
        _seed_user(
            db, "demo1@example.com", "Chaithanya", "B.Tech",
            [
                {"name": "Python", "skill": "Intermediate", "topics": ["Loops", "Recursion", "OOP", "Data Structures"], "weak": ["Recursion"]},
                {"name": "DBMS", "skill": "Beginner", "topics": ["Normalization", "SQL Joins", "Transactions"], "weak": ["Normalization"]},
                {"name": "Machine Learning", "skill": "Intermediate", "topics": ["Regression", "Classification", "Neural Networks"]},
            ],
            quiz_score=64.0, study_minutes=150, days_active=7,
        )
        _seed_user(
            db, "demo2@example.com", "Priya", "High School",
            [
                {"name": "Mathematics", "skill": "Intermediate", "topics": ["Algebra", "Calculus", "Trigonometry"], "weak": ["Calculus"]},
                {"name": "Physics", "skill": "Beginner", "topics": ["Kinematics", "Thermodynamics"], "weak": ["Thermodynamics"]},
            ],
            quiz_score=88.0, study_minutes=60, days_active=2,
        )
    print("Seeding complete.")


if __name__ == "__main__":
    seed()

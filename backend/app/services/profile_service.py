from sqlalchemy.orm import Session

from ..models import User, UserProfile, Subject, Topic
from .gamification_service import ensure_achievement_defs


def complete_onboarding(
    db: Session, user: User, data: dict
) -> dict:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    profile.name = data.get("name") or user.full_name
    profile.education_level = data.get("education_level", "")
    profile.learning_style = data.get("learning_style", "Visual")
    profile.target_score = data.get("target_score", 0)
    profile.exam_date = data.get("exam_date", "")
    profile.daily_study_minutes = data.get("daily_study_minutes", 120)
    profile.goals = data.get("goals", "")

    user.full_name = profile.name
    user.is_onboarded = True
    db.add(profile)
    db.add(user)

    for s in data.get("subjects", []):
        name = (s.get("name") or "").strip()
        if not name:
            continue
        subj = Subject(
            user_id=user.id,
            name=name,
            skill_level=s.get("skill_level", "Beginner"),
            color=s.get("color", None),
        )
        db.add(subj)
        db.flush()
        for topic in s.get("topics", []):
            tname = (topic.get("name") or "").strip()
            if tname:
                db.add(Topic(user_id=user.id, subject_id=subj.id, name=tname))

    ensure_achievement_defs(db)
    db.commit()
    db.refresh(user)
    return {"user_id": user.id}


def update_profile(db: Session, user: User, data: dict):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    for k, v in data.items():
        if hasattr(profile, k):
            setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return profile


def add_subject(db: Session, user: User, name: str, skill_level: str = "Beginner", color: str = None):
    existing = db.query(Subject).filter(Subject.user_id == user.id, Subject.name.ilike(name)).first()
    if existing:
        raise ValueError("Subject already exists")
    subj = Subject(user_id=user.id, name=name, skill_level=skill_level, color=color)
    db.add(subj)
    db.commit()
    db.refresh(subj)
    return subj


def update_subject(db: Session, user: User, subject_id: int, data: dict):
    subj = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == user.id).first()
    if not subj:
        raise ValueError("Subject not found")
    for k, v in data.items():
        if hasattr(subj, k):
            setattr(subj, k, v)
    db.commit()
    db.refresh(subj)
    return subj


def delete_subject(db: Session, user: User, subject_id: int):
    subj = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == user.id).first()
    if not subj:
        raise ValueError("Subject not found")
    db.delete(subj)
    db.commit()


def add_topic(db: Session, user: User, subject_id: int, name: str):
    subj = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == user.id).first()
    if not subj:
        raise ValueError("Subject not found")
    topic = Topic(user_id=user.id, subject_id=subject_id, name=name)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


def get_subjects(db: Session, user: User) -> list[Subject]:
    return db.query(Subject).filter(Subject.user_id == user.id).order_by(Subject.name).all()

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, UserProfile, Subject, Topic
from ..schemas import (
    OnboardingIn, OnboardingOut, ProfileIn, ProfileOut, SubjectIn, SubjectOut,
    TopicIn, TopicOut, ChangePasswordIn, UserSettingsIn, UserSettingsOut,
)
from ..services.profile_service import (
    complete_onboarding, update_profile, add_subject, update_subject,
    delete_subject, add_topic, get_subjects,
)
from ..services.auth_service import change_password, AuthError
from ..ai import get_ai_provider
from ..core.config import settings
from .deps import get_current_user

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("/onboarding", response_model=OnboardingOut)
def onboarding_endpoint(data: OnboardingIn, db: Session = Depends(get_db),
                        user: User = Depends(get_current_user)):
    complete_onboarding(db, user, data.model_dump())
    db.refresh(user)
    subjects = get_subjects(db, user)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    return {
        "user": user,
        "profile": profile,
        "subjects": subjects,
    }


@router.get("/profile", response_model=ProfileOut)
def get_profile_endpoint(db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.patch("/profile", response_model=ProfileOut)
def patch_profile_endpoint(data: ProfileIn, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    return update_profile(db, user, data.model_dump(exclude_unset=True))


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects_endpoint(db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    return get_subjects(db, user)


@router.post("/subjects", response_model=SubjectOut, status_code=201)
def create_subject_endpoint(data: SubjectIn, db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    try:
        return add_subject(db, user, data.name, data.skill_level, data.color)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/subjects/{subject_id}", response_model=SubjectOut)
def patch_subject_endpoint(subject_id: int, data: SubjectIn, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    try:
        return update_subject(db, user, subject_id, data.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/subjects/{subject_id}", status_code=204)
def delete_subject_endpoint(subject_id: int, db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    try:
        delete_subject(db, user, subject_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/topics", response_model=TopicOut, status_code=201)
def create_topic_endpoint(data: TopicIn, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    try:
        return add_topic(db, user, data.subject_id, data.name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/change-password", status_code=200)
def change_password_endpoint(data: ChangePasswordIn, db: Session = Depends(get_db),
                             user: User = Depends(get_current_user)):
    try:
        change_password(db, user, data.current_password, data.new_password)
    except AuthError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"detail": "Password updated"}


@router.get("/settings", response_model=UserSettingsOut)
def get_settings_endpoint(db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    return {
        "ai_provider": settings.AI_PROVIDER,
        "theme": _theme(user.id),
        "notifications_enabled": True,
        "learning_style": profile.learning_style if profile else "Visual",
        "daily_study_minutes": profile.daily_study_minutes if profile else 120,
    }


@router.patch("/settings", response_model=UserSettingsOut)
def patch_settings_endpoint(data: UserSettingsIn, db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    payload = data.model_dump(exclude_unset=True)
    if payload.get("learning_style") is not None:
        profile.learning_style = payload["learning_style"]
    if payload.get("daily_study_minutes") is not None:
        profile.daily_study_minutes = payload["daily_study_minutes"]
    db.add(profile)
    db.commit()
    return {
        "ai_provider": settings.AI_PROVIDER,
        "theme": _theme(user.id),
        "notifications_enabled": True,
        "learning_style": profile.learning_style,
        "daily_study_minutes": profile.daily_study_minutes,
    }


def _theme(user_id: int) -> str:
    from ..core.database import SessionLocal
    return "system"

from sqlalchemy.orm import Session

from ..core.security import hash_password, verify_password, create_access_token
from ..models import User, UserProfile
from .gamification_service import ensure_achievement_defs


class AuthError(Exception):
    pass


def register(db: Session, email: str, password: str, full_name: str = "") -> User:
    email = email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise AuthError("An account with this email already exists.")
    user = User(
        email=email,
        full_name=full_name,
        hashed_password=hash_password(password),
    )
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.id, name=full_name))
    ensure_achievement_defs(db)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        raise AuthError("Invalid email or password.")
    if not user.is_active:
        raise AuthError("This account has been disabled.")
    return user


def change_password(db: Session, user: User, current: str, new: str):
    if not verify_password(current, user.hashed_password):
        raise AuthError("Current password is incorrect.")
    user.hashed_password = hash_password(new)
    db.add(user)
    db.commit()

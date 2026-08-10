from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import create_access_token
from ..models import User
from ..schemas import RegisterIn, LoginIn, TokenOut, UserOut
from ..services.auth_service import register, authenticate, AuthError
from ..services.gamification_service import update_streak
from .deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register_endpoint(data: RegisterIn, db: Session = Depends(get_db)):
    try:
        user = register(db, data.email, data.password, data.full_name)
    except AuthError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"access_token": create_access_token(str(user.id))}


@router.post("/login", response_model=TokenOut)
def login_endpoint(data: LoginIn, db: Session = Depends(get_db)):
    try:
        user = authenticate(db, data.email, data.password)
    except AuthError as e:
        raise HTTPException(status_code=401, detail=str(e))
    update_streak(db, user)
    db.commit()
    return {"access_token": create_access_token(str(user.id))}


@router.get("/me", response_model=UserOut)
def me_endpoint(user: User = Depends(get_current_user)):
    return user

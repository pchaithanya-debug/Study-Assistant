from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, Subject
from ..schemas import StudySessionIn, StudySessionOut
from ..services.analytics_service import add_study_session
from .deps import get_current_user

router = APIRouter(prefix="/api/timer", tags=["timer"])


@router.post("/sessions", response_model=StudySessionOut, status_code=201)
def record_session_endpoint(data: StudySessionIn, db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    if data.subject_id:
        subj = db.query(Subject).filter(Subject.id == data.subject_id, Subject.user_id == user.id).first()
        if not subj:
            raise HTTPException(status_code=404, detail="Subject not found")
        subject_name = subj.name
    else:
        subject_name = data.subject_name
    result = add_study_session(
        db, user,
        subject_id=data.subject_id,
        subject_name=subject_name,
        topic=data.topic,
        mode=data.mode,
        duration_minutes=max(1, data.duration_minutes),
    )
    return StudySessionOut(**result)


@router.get("/sessions", response_model=list[StudySessionOut])
def list_sessions_endpoint(db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    from ..models import StudySession
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user.id)
        .order_by(StudySession.start_time.desc())
        .limit(100)
        .all()
    )
    return [
        StudySessionOut(
            id=s.id,
            subject_id=s.subject_id,
            subject_name=s.subject_name,
            topic=s.topic,
            mode=s.mode,
            duration_minutes=s.duration_minutes,
            completed=s.completed,
            created_at=s.start_time,
        )
        for s in sessions
    ]

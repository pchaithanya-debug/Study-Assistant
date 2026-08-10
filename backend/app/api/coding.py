from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import CodingAnalyzeIn, CodingAnalyzeOut
from ..services.coding_service import analyze, CodingError
from .deps import get_current_user

router = APIRouter(prefix="/api/coding", tags=["coding"])


@router.post("/analyze", response_model=CodingAnalyzeOut)
def analyze_endpoint(data: CodingAnalyzeIn, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    try:
        result = analyze(db, user, data.language, data.code, data.problem, data.mode)
    except CodingError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@router.get("/history")
def coding_history_endpoint(limit: int = 20, db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    from ..models import CodingSession
    sessions = (
        db.query(CodingSession)
        .filter(CodingSession.user_id == user.id)
        .order_by(CodingSession.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": s.id,
            "language": s.language,
            "problem": s.problem,
            "created_at": s.created_at,
            "preview": s.code[:120],
        }
        for s in sessions
    ]

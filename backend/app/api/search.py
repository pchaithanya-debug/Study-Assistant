from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import SearchResult
from ..services.search_service import global_search
from .deps import get_current_user

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", response_model=list[SearchResult])
def search_endpoint(q: str = "", db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    return global_search(db, user, q)

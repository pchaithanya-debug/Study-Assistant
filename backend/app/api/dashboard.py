from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import DashboardOut
from ..services.analytics_service import dashboard as build_dashboard
from .deps import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def dashboard_endpoint(db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    data = build_dashboard(db, user)
    return DashboardOut(**data)

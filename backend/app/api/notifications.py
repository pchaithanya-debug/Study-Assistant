from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import NotificationOut
from ..services.notification_service import (
    list_notifications, mark_read, mark_all_read, unread_count,
)
from .deps import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
def notifications_endpoint(unread_only: bool = False, limit: int = 50,
                           db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    return list_notifications(db, user, unread_only=unread_only, limit=limit)


@router.get("/unread-count", response_model=dict)
def unread_count_endpoint(db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    return {"count": unread_count(db, user)}


@router.post("/{notification_id}/read")
def mark_read_endpoint(notification_id: int, db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    mark_read(db, user, notification_id)
    return {"detail": "ok"}


@router.post("/read-all")
def mark_all_endpoint(db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    mark_all_read(db, user)
    return {"detail": "ok"}

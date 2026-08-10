from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, Achievement, UserAchievement
from ..schemas import AchievementOut
from .deps import get_current_user

router = APIRouter(prefix="/api", tags=["gamification"])


@router.get("/achievements", response_model=list[AchievementOut])
def achievements_endpoint(db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    from ..services.gamification_service import check_and_unlock, ensure_achievement_defs
    ensure_achievement_defs(db)
    check_and_unlock(db, user)
    db.commit()

    unlocked_map = {
        ua.achievement_id: ua.unlocked_at
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == user.id).all()
    }
    all_ach = db.query(Achievement).all()
    out = []
    for a in all_ach:
        out.append(
            AchievementOut(
                id=a.id,
                code=a.code,
                title=a.title,
                description=a.description,
                icon=a.icon,
                xp_reward=a.xp_reward,
                unlocked_at=unlocked_map.get(a.id),
            )
        )
    return out


@router.get("/challenge/today", response_model=dict)
def today_challenge_endpoint(db: Session = Depends(get_db),
                             user: User = Depends(get_current_user)):
    from ..analytics.recommendation_engine import generate_daily_challenge
    ch = generate_daily_challenge(db, user)
    if not ch:
        return {"challenge": None}
    return {
        "challenge": {
            "id": ch.id,
            "date": ch.date,
            "subject": ch.subject,
            "topic": ch.topic,
            "title": ch.title,
            "question_count": ch.question_count,
            "duration_minutes": ch.duration_minutes,
            "xp_reward": ch.xp_reward,
            "status": ch.status,
        }
    }


@router.post("/challenge/today/complete")
def complete_challenge_endpoint(db: Session = Depends(get_db),
                                user: User = Depends(get_current_user)):
    from datetime import date
    from ..models import DailyChallenge
    from ..services.gamification_service import add_xp, notify
    ch = db.query(DailyChallenge).filter(
        DailyChallenge.user_id == user.id,
        DailyChallenge.date == date.today().isoformat(),
    ).first()
    if not ch:
        return {"detail": "No challenge today", "xp": 0}
    if ch.status == "completed":
        return {"detail": "Already completed", "xp": 0}
    ch.status = "completed"
    db.add(ch)
    add_xp(db, user, ch.xp_reward, "challenge")
    notify(db, user.id, "Daily challenge complete",
           f"Challenge done! +{ch.xp_reward} XP.", "achievement", "/achievements")
    db.commit()
    return {"detail": "Completed", "xp": ch.xp_reward}

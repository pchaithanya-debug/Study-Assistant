"""AI-powered, adaptive study planner."""
import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..models import User, UserProfile, Subject, Topic, StudyPlan, StudyTask
from ..ai import get_ai_provider
from ..ai.context_builder import build_plan_context
from ..ai.prompts.planner import planner_prompt
from ..analytics.weakness import analyze_weaknesses
from ..services.gamification_service import notify


class PlannerError(Exception):
    pass


def generate_plan(db: Session, user: User, days: int = 7, daily_minutes: int | None = None,
                  title: str = "My Study Plan") -> StudyPlan:
    days = max(2, min(days, 30))
    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    if not subjects:
        raise PlannerError("Add at least one subject before generating a study plan.")

    ctx = build_plan_context(db, user)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    daily = daily_minutes or (profile.daily_study_minutes if profile else 120)

    start = date.today().isoformat()
    end = (date.today() + timedelta(days=days - 1)).isoformat()

    tasks = _rule_based_tasks(db, user, subjects, days, daily)

    # Try AI for a smarter plan; fall back to rule-based if unavailable.
    provider = get_ai_provider()
    if provider.name != "mock":
        try:
            system, user_prompt = planner_prompt(
                ctx["profile"], ctx["subjects"], ctx["weak_topics"], ctx["strong_topics"],
                days, start, daily,
            )
            data = provider.generate_json(system, user_prompt, "plan")
            ai_tasks = data.get("tasks") if data else None
            if isinstance(ai_tasks, list) and ai_tasks and _valid_ai_tasks(ai_tasks):
                tasks = _map_ai_tasks(ai_tasks, subjects)
        except Exception:
            pass

    plan = StudyPlan(user_id=user.id, title=title, start_date=start, end_date=end)
    db.add(plan)
    db.flush()
    for t in tasks:
        db.add(
            StudyTask(
                user_id=user.id,
                plan_id=plan.id,
                title=t["title"],
                subject_id=t.get("subject_id"),
                subject_name=t.get("subject_name", ""),
                topic=t.get("topic", ""),
                date=t["date"],
                start_time=t.get("start_time", "18:00"),
                duration_minutes=t.get("duration_minutes", 30),
                priority=t.get("priority", 2),
                status="pending",
                task_type=t.get("task_type", "study"),
            )
        )
    db.commit()
    db.refresh(plan)
    notify(db, user.id, "Study plan generated", f"Your {days}-day plan is ready in the Planner.", "plan", "/planner")
    from .gamification_service import check_and_unlock
    check_and_unlock(db, user)
    db.commit()
    return plan


def _valid_ai_tasks(tasks) -> bool:
    for t in tasks:
        if not isinstance(t, dict):
            return False
        if not (t.get("title") or "").strip():
            return False
        if not (t.get("date") or "").strip():
            return False
    return True


def _map_ai_tasks(ai_tasks, subjects) -> list[dict]:
    subj_by_name = {s.name.lower(): s for s in subjects}
    tasks = []
    for t in ai_tasks:
        sname = str(t.get("subject", "")).strip()
        subj = subj_by_name.get(sname.lower())
        tasks.append(
            {
                "title": t.get("title", "Study session"),
                "subject_id": subj.id if subj else None,
                "subject_name": subj.name if subj else sname,
                "topic": t.get("topic", ""),
                "date": t.get("date", ""),
                "start_time": t.get("start_time", "18:00"),
                "duration_minutes": int(t.get("duration_minutes", 30)),
                "priority": int(t.get("priority", 2)),
                "task_type": t.get("task_type", "study") if t.get("task_type") in ("study", "revision", "practice", "quiz") else "study",
            }
        )
    return tasks


def _rule_based_tasks(db, user, subjects, days, daily_minutes) -> list[dict]:
    """Deterministic plan built from real topics + weak areas."""
    weak = {t["topic"].lower(): t for t in analyze_weaknesses(db, user.id)}
    tasks = []
    slots = max(2, daily_minutes // 30)
    day = date.today()
    for d in range(days):
        day = date.today() + timedelta(days=d)
        for slot in range(slots):
            subj = subjects[(d + slot) % len(subjects)]
            topics = db.query(Topic).filter(Topic.subject_id == subj.id).all()
            if not topics:
                tasks.append(_mk_task(subj, None, f"Review {subj.name} basics", day, slot, "study", priority=3))
                continue
            # prefer weak topics twice as often
            candidates = list(topics)
            weak_t = [t for t in topics if t.name.lower() in weak]
            pick = random.Random(f"{day}-{slot}").choice(
                candidates + candidates + weak_t
            ) if weak_t else candidates[(d + slot) % len(candidates)]
            is_weak = pick.name.lower() in weak
            task_type = "quiz" if (slot % 3 == 2) else ("revision" if (d + slot) % 4 == 3 else ("practice" if is_weak else "study"))
            priority = 1 if is_weak else 2
            tasks.append(
                _mk_task(
                    subj, pick.name,
                    f"{task_type.capitalize()}: {pick.name}" if task_type != "quiz" else f"Quiz on {pick.name}",
                    day, slot, task_type, priority,
                )
            )
    return tasks


def _mk_task(subj, topic_name, title, day, slot, task_type, priority) -> dict:
    hour = 9 + slot * 2
    return {
        "title": title,
        "subject_id": subj.id,
        "subject_name": subj.name,
        "topic": topic_name or "",
        "date": day.isoformat(),
        "start_time": f"{hour:02d}:00",
        "duration_minutes": 30,
        "priority": priority,
        "task_type": task_type,
    }


def get_user_plans(db: Session, user: User) -> list[StudyPlan]:
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user.id)
        .order_by(StudyPlan.created_at.desc())
        .all()
    )


def get_active_plan(db: Session, user: User) -> StudyPlan | None:
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user.id, StudyPlan.status == "active")
        .order_by(StudyPlan.created_at.desc())
        .first()
    )


def get_user_task(db: Session, user: User, task_id: int) -> StudyTask | None:
    return db.query(StudyTask).filter(
        StudyTask.id == task_id, StudyTask.user_id == user.id
    ).first()


def update_task(db: Session, user: User, task_id: int, data: dict) -> StudyTask:
    task = get_user_task(db, user, task_id)
    if not task:
        raise PlannerError("Task not found")
    if "status" in data:
        task.status = data["status"]
        if data["status"] == "completed":
            from .gamification_service import add_xp, check_and_unlock, update_streak, notify
            add_xp(db, user, 20, "task")
            update_streak(db, user)
            check_and_unlock(db, user)
            from datetime import datetime, timezone
            task.completed_at = datetime.now(timezone.utc)
            notify(db, user.id, "Task completed",
                   f"Great job finishing \"{task.title}\". +20 XP.", "task", "/planner")
    if "date" in data:
        task.date = data["date"]
        task.status = "rescheduled"
    for k in ("duration_minutes", "priority"):
        if k in data:
            setattr(task, k, data[k])
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

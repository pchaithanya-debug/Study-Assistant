from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import PlanGenerateIn, StudyPlanOut, TaskPatchIn, StudyTaskOut
from ..services.planner_service import (
    generate_plan, get_user_plans, get_active_plan, get_user_task, update_task,
    PlannerError,
)
from .deps import get_current_user

router = APIRouter(prefix="/api/planner", tags=["planner"])


@router.post("/generate", response_model=StudyPlanOut, status_code=201)
def generate_plan_endpoint(data: PlanGenerateIn, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    try:
        plan = generate_plan(
            db, user,
            days=data.days,
            daily_minutes=data.daily_minutes,
            title=data.title,
        )
    except PlannerError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _plan_out(plan)


@router.get("", response_model=list[StudyPlanOut])
def list_plans_endpoint(db: Session = Depends(get_db),
                        user: User = Depends(get_current_user)):
    return [_plan_out(p) for p in get_user_plans(db, user)]


@router.get("/active", response_model=StudyPlanOut | None)
def active_plan_endpoint(db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    plan = get_active_plan(db, user)
    return _plan_out(plan) if plan else None


@router.patch("/tasks/{task_id}", response_model=StudyTaskOut)
def patch_task_endpoint(task_id: int, data: TaskPatchIn, db: Session = Depends(get_db),
                        user: User = Depends(get_current_user)):
    try:
        task = update_task(db, user, task_id, data.model_dump(exclude_unset=True))
    except PlannerError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return StudyTaskOut(
        id=task.id,
        title=task.title,
        subject_id=task.subject_id,
        subject_name=task.subject_name,
        topic=task.topic,
        date=task.date,
        start_time=task.start_time,
        duration_minutes=task.duration_minutes,
        priority=task.priority,
        status=task.status,
        task_type=task.task_type,
    )


def _plan_out(plan) -> StudyPlanOut:
    tasks = []
    for t in sorted(plan.tasks, key=lambda x: (x.date, x.start_time)):
        tasks.append(
            StudyTaskOut(
                id=t.id,
                title=t.title,
                subject_id=t.subject_id,
                subject_name=t.subject_name,
                topic=t.topic,
                date=t.date,
                start_time=t.start_time,
                duration_minutes=t.duration_minutes,
                priority=t.priority,
                status=t.status,
                task_type=t.task_type,
            )
        )
    return StudyPlanOut(
        id=plan.id,
        title=plan.title,
        start_date=plan.start_date,
        end_date=plan.end_date,
        status=plan.status,
        created_at=plan.created_at,
        tasks=tasks,
    )

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.schedule import ScheduledSlot
from app.schemas.project import ProjectCreate, ProjectDashboard, ProjectResponse, ProjectUpdate
from app.schemas.task import SlotDetail
from app.services.scheduler import schedule_project_blocks

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])

_RESCHEDULE_TRIGGER_FIELDS = {"total_hours", "deadline", "daily_budget_minutes", "time_category"}


def _project_to_response(project: Project, db: Session) -> ProjectResponse:
    blocks = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.slot_type == "project_block",
            ScheduledSlot.ref_id == project.id,
            ScheduledSlot.status == "scheduled",
        )
        .order_by(ScheduledSlot.start_time)
        .all()
    )
    response = ProjectResponse.model_validate(project)
    response.scheduled_blocks = [SlotDetail.model_validate(b) for b in blocks]
    return response


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(
        title=body.title,
        description=body.description,
        total_hours=body.total_hours,
        deadline=body.deadline,
        daily_budget_minutes=body.daily_budget_minutes,
        time_category=body.time_category,
        color_hex=body.color_hex,
        reminder_minutes=body.reminder_minutes,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    schedule_project_blocks(project, db)
    db.refresh(project)

    return _project_to_response(project, db)


@router.get("", response_model=list[ProjectResponse])
def list_projects(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Project)
    if status:
        query = query.filter(Project.status == status)
    projects = query.order_by(Project.deadline).all()
    return [_project_to_response(p, db) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return _project_to_response(project, db)


@router.get("/{project_id}/dashboard", response_model=ProjectDashboard)
def get_project_dashboard(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    total_minutes = int(project.total_hours * 60)
    remaining_minutes = max(0, total_minutes - project.logged_minutes)
    progress_pct = round((project.logged_minutes / total_minutes * 100) if total_minutes > 0 else 0, 1)

    today = date.today()
    deadline_date = date.fromisoformat(project.deadline)
    days_remaining = max(0, (deadline_date - today).days)

    # Count future scheduled blocks
    all_blocks = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.slot_type == "project_block",
            ScheduledSlot.ref_id == project_id,
        )
        .all()
    )
    blocks_scheduled = sum(1 for b in all_blocks if b.status == "scheduled")
    blocks_completed = sum(1 for b in all_blocks if b.status == "completed")

    # Project completion date based on remaining minutes and daily budget
    if remaining_minutes <= 0:
        projected_completion = today.isoformat()
        on_track = True
    elif project.daily_budget_minutes > 0:
        days_needed = remaining_minutes / project.daily_budget_minutes
        projected_date = today + timedelta(days=int(days_needed) + 1)
        projected_completion = projected_date.isoformat()
        on_track = projected_date <= deadline_date
    else:
        projected_completion = None
        on_track = False

    return ProjectDashboard(
        project_id=project_id,
        title=project.title,
        total_minutes=total_minutes,
        logged_minutes=project.logged_minutes,
        remaining_minutes=remaining_minutes,
        progress_pct=progress_pct,
        deadline=project.deadline,
        days_remaining=days_remaining,
        daily_budget_minutes=project.daily_budget_minutes,
        blocks_scheduled=blocks_scheduled,
        blocks_completed=blocks_completed,
        on_track=on_track,
        projected_completion=projected_completion,
        status=project.status,
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, body: ProjectUpdate, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    updates = body.model_dump(exclude_unset=True)
    needs_reschedule = bool(_RESCHEDULE_TRIGGER_FIELDS & set(updates.keys()))

    for field, value in updates.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)

    if needs_reschedule:
        schedule_project_blocks(project, db)

    return _project_to_response(project, db)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Delete associated scheduled slots
    db.query(ScheduledSlot).filter(
        ScheduledSlot.slot_type == "project_block",
        ScheduledSlot.ref_id == project_id,
    ).delete(synchronize_session=False)

    db.delete(project)
    db.commit()

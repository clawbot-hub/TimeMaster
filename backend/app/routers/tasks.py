from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schedule import ScheduledSlot
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate, SlotDetail
from app.services.scheduler import (
    NoAvailableSlotError,
    SlotConflictError,
    assign_slot,
    reschedule_all,
)
from datetime import date

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


def _task_to_response(task: Task, db: Session) -> TaskResponse:
    slot = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.slot_type.in_(["task", "event"]),
            ScheduledSlot.ref_id == task.id,
            ScheduledSlot.status == "scheduled",
        )
        .order_by(ScheduledSlot.start_time)
        .first()
    )
    slot_detail = SlotDetail.model_validate(slot) if slot else None
    response = TaskResponse.model_validate(task)
    response.slot = slot_detail
    return response


@router.post("", response_model=TaskResponse, status_code=201)
def create_task(body: TaskCreate, db: Session = Depends(get_db)):
    task = Task(
        item_type=body.item_type,
        title=body.title,
        description=body.description,
        duration_minutes=body.duration_minutes,
        time_category=body.time_category,
        color_hex=body.color_hex,
        reminder_minutes=body.reminder_minutes,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    try:
        assign_slot(
            ref_id=task.id,
            slot_type=body.item_type,
            duration_minutes=body.duration_minutes,
            time_category=body.time_category,
            db=db,
            preferred_start=body.preferred_start,
        )
    except SlotConflictError as e:
        db.delete(task)
        db.commit()
        conflict = e.conflicting_slot
        raise HTTPException(
            status_code=409,
            detail=f"Conflicts with slot {conflict.id} ({conflict.start_time} – {conflict.end_time})",
        )
    except NoAvailableSlotError as e:
        db.delete(task)
        db.commit()
        raise HTTPException(status_code=422, detail=str(e))

    return _task_to_response(task, db)


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    date: Optional[str] = None,
    item_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Task)
    if item_type:
        query = query.filter(Task.item_type == item_type)
    tasks = query.order_by(Task.created_at).all()

    results = []
    for task in tasks:
        slot_query = db.query(ScheduledSlot).filter(
            ScheduledSlot.slot_type.in_(["task", "event"]),
            ScheduledSlot.ref_id == task.id,
        )
        if date:
            slot_query = slot_query.filter(ScheduledSlot.start_time.startswith(date))
        if status:
            slot_query = slot_query.filter(ScheduledSlot.status == status)
        else:
            slot_query = slot_query.filter(ScheduledSlot.status == "scheduled")

        slot = slot_query.order_by(ScheduledSlot.start_time).first()
        if date and not slot:
            continue  # Skip tasks with no slot on the requested date

        slot_detail = SlotDetail.model_validate(slot) if slot else None
        response = TaskResponse.model_validate(task)
        response.slot = slot_detail
        results.append(response)

    return results


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return _task_to_response(task, db)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, body: TaskUpdate, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    updates = body.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)

    # If duration changed, reschedule auto-assigned slots
    if "duration_minutes" in updates or "time_category" in updates:
        reschedule_all(date.today(), db)

    return _task_to_response(task, db)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Delete associated slots
    db.query(ScheduledSlot).filter(
        ScheduledSlot.slot_type.in_(["task", "event"]),
        ScheduledSlot.ref_id == task_id,
    ).delete(synchronize_session=False)

    db.delete(task)
    db.commit()

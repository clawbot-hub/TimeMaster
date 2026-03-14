from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.schedule import ScheduledSlot
from app.models.task import Task
from app.schemas.schedule import (
    DaySchedule,
    LockResponse,
    MoveRequest,
    RescheduleResult,
    SlotWithMeta,
    WeekSchedule,
)
from app.services.scheduler import SlotConflictError, has_conflict, reschedule_all

router = APIRouter(prefix="/api/v1/schedule", tags=["schedule"])


def _resolve_title_color(slot: ScheduledSlot, db: Session) -> tuple[str, str]:
    """Resolve the display title and color for a slot from its referenced item."""
    if slot.slot_type in ("task", "event"):
        task = db.get(Task, slot.ref_id)
        if task:
            return task.title, task.color_hex
    elif slot.slot_type == "project_block":
        project = db.get(Project, slot.ref_id)
        if project:
            return f"{project.title} (block)", project.color_hex
    return "Unknown", "#888888"


def _slot_to_meta(slot: ScheduledSlot, db: Session) -> SlotWithMeta:
    title, color = _resolve_title_color(slot, db)
    return SlotWithMeta(
        slot_id=slot.id,
        slot_type=slot.slot_type,
        ref_id=slot.ref_id,
        title=title,
        color_hex=color,
        start_time=slot.start_time,
        end_time=slot.end_time,
        is_user_set=slot.is_user_set,
        is_locked=slot.is_locked,
        out_of_category=slot.out_of_category,
        status=slot.status,
    )


def _get_slots_for_date(day: date, db: Session) -> list[ScheduledSlot]:
    day_str = day.isoformat()
    # SQLite stores datetime as strings like "2026-03-14T09:00:00"
    next_day_str = (day + timedelta(days=1)).isoformat()
    return (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.start_time >= day_str,
            ScheduledSlot.start_time < next_day_str,
        )
        .order_by(ScheduledSlot.start_time)
        .all()
    )


@router.get("/day", response_model=DaySchedule)
def get_day_schedule(
    date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    target_date = datetime.fromisoformat(date).date() if date else datetime.now(timezone.utc).date()
    slots = _get_slots_for_date(target_date, db)
    return DaySchedule(
        date=target_date.isoformat(),
        slots=[_slot_to_meta(s, db) for s in slots],
    )


@router.get("/week", response_model=WeekSchedule)
def get_week_schedule(
    week_start: Optional[str] = None,
    db: Session = Depends(get_db),
):
    if week_start:
        start = datetime.fromisoformat(week_start).date()
    else:
        today = datetime.now(timezone.utc).date()
        start = today - timedelta(days=today.weekday())  # Monday

    days = []
    for i in range(7):
        day = start + timedelta(days=i)
        slots = _get_slots_for_date(day, db)
        days.append(DaySchedule(
            date=day.isoformat(),
            slots=[_slot_to_meta(s, db) for s in slots],
        ))

    return WeekSchedule(week_start=start.isoformat(), days=days)


@router.post("/slots/{slot_id}/lock", response_model=LockResponse)
def lock_slot(slot_id: int, db: Session = Depends(get_db)):
    slot = db.get(ScheduledSlot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    slot.is_locked = 1
    db.commit()
    return LockResponse(slot_id=slot_id, is_locked=1)


@router.delete("/slots/{slot_id}/lock", response_model=LockResponse)
def unlock_slot(slot_id: int, db: Session = Depends(get_db)):
    slot = db.get(ScheduledSlot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    slot.is_locked = 0
    db.commit()
    return LockResponse(slot_id=slot_id, is_locked=0)


@router.patch("/slots/{slot_id}/move", response_model=SlotWithMeta)
def move_slot(slot_id: int, body: MoveRequest, db: Session = Depends(get_db)):
    slot = db.get(ScheduledSlot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    # Calculate new end time
    original_start = datetime.fromisoformat(slot.start_time)
    original_end = datetime.fromisoformat(slot.end_time)
    duration = original_end - original_start

    new_start_str = body.new_start_time.replace("Z", "+00:00")
    new_start = datetime.fromisoformat(new_start_str).replace(tzinfo=None)
    new_end = new_start + duration

    conflict = has_conflict(new_start, new_end, db, exclude_slot_id=slot_id)
    if conflict:
        raise HTTPException(
            status_code=409,
            detail=f"Conflicts with slot {conflict.id} ({conflict.start_time} – {conflict.end_time})",
        )

    slot.start_time = new_start.isoformat()
    slot.end_time = new_end.isoformat()
    slot.is_user_set = 1  # Moving a slot makes it user-set
    db.commit()
    db.refresh(slot)
    return _slot_to_meta(slot, db)


@router.post("/reschedule", response_model=RescheduleResult)
def trigger_reschedule(
    from_date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    target = datetime.fromisoformat(from_date).date() if from_date else date.today()
    result = reschedule_all(target, db)
    return RescheduleResult(**result)


@router.post("/slots/{slot_id}/skip", response_model=SlotWithMeta)
def skip_slot(slot_id: int, db: Session = Depends(get_db)):
    slot = db.get(ScheduledSlot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    slot.status = "skipped"
    db.commit()
    db.refresh(slot)
    return _slot_to_meta(slot, db)

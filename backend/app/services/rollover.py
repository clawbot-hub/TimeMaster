"""
Rollover logic for incomplete/partial slots.

- Task/Event: create a new slot with remaining_minutes on the next available day
- Project: re-run schedule_project_blocks (gap is handled automatically)
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.schedule import ScheduledSlot
from app.services.scheduler import NoAvailableSlotError, assign_slot, schedule_project_blocks


def rollover_slot(slot: ScheduledSlot, remaining_minutes: int, db: Session) -> ScheduledSlot | None:
    """
    Create a follow-up slot for an incomplete/partial slot.

    For task/event: assigns a new slot with remaining_minutes starting the
    day after the original slot ended.

    For project_block: re-runs full project scheduling (the logged_minutes
    gap is accounted for automatically).

    Returns the new ScheduledSlot (task/event) or None (project or error).
    """
    from app.models.task import Task
    from app.models.project import Project

    if slot.slot_type in ("task", "event"):
        task = db.get(Task, slot.ref_id)
        if not task:
            return None
        original_end = datetime.fromisoformat(slot.end_time)
        end_date = original_end.date() if original_end.tzinfo is None else original_end.astimezone(timezone.utc).date()
        search_from = end_date + timedelta(days=1)
        try:
            return assign_slot(
                ref_id=task.id,
                slot_type=slot.slot_type,
                duration_minutes=remaining_minutes,
                time_category=task.time_category,
                db=db,
                search_from=search_from,
            )
        except NoAvailableSlotError:
            return None

    elif slot.slot_type == "project_block":
        project = db.get(Project, slot.ref_id)
        if project:
            schedule_project_blocks(project, db)
        return None

    return None

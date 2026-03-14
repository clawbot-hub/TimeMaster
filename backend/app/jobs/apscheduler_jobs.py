"""
APScheduler background jobs for TimeMaster.

Three jobs:
1. reminder_check  — fires every minute; sends push reminders for slots starting soon
2. completion_prompt — fires every minute; prompts for slots that ended 0–5 min ago
3. nightly_rollover — fires daily at 23:30; marks unresolved slots incomplete and rolls over
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_db() -> Session:
    from app.database import SessionLocal
    return SessionLocal()


# ---------------------------------------------------------------------------
# Job 1: Reminder check
# ---------------------------------------------------------------------------

def reminder_check_job(db: Session | None = None) -> int:
    """
    Send push reminders for slots whose start time falls within the next
    `reminder_minutes` from now (default: 15 min).

    Skips slots that already have a notification log of type 'reminder'.
    Returns the number of notifications sent.
    """
    from app.models.notification import NotificationLog
    from app.models.schedule import ScheduledSlot
    from app.models.task import Task
    from app.models.project import Project
    from app.services.push import broadcast_notification

    own_db = db is None
    if own_db:
        db = _get_db()

    try:
        now = _now()
        window_end = now + timedelta(minutes=15)

        upcoming = (
            db.query(ScheduledSlot)
            .filter(
                ScheduledSlot.status == "scheduled",
                ScheduledSlot.start_time > now.isoformat(),
                ScheduledSlot.start_time <= window_end.isoformat(),
            )
            .all()
        )

        sent = 0
        for slot in upcoming:
            already_notified = db.query(NotificationLog).filter(
                NotificationLog.slot_id == slot.id,
                NotificationLog.notification_type == "reminder",
                NotificationLog.status == "sent",
            ).first()
            if already_notified:
                continue

            title = _resolve_title(slot, db)
            start_dt = datetime.fromisoformat(slot.start_time)
            end_dt = datetime.fromisoformat(slot.end_time)

            payload = {
                "title": f"Starting soon: {title}",
                "body": f"{start_dt.strftime('%I:%M %p')} – {end_dt.strftime('%I:%M %p')}",
                "tag": f"reminder-slot-{slot.id}",
                "data": {
                    "slot_id": slot.id,
                    "notification_type": "reminder",
                },
            }
            broadcast_notification(slot.id, "reminder", payload, db)
            sent += 1

        return sent
    finally:
        if own_db:
            db.close()


# ---------------------------------------------------------------------------
# Job 2: Completion prompt
# ---------------------------------------------------------------------------

def completion_prompt_job(db: Session | None = None) -> int:
    """
    Send completion prompts for slots that ended 0–5 minutes ago and have
    no completion record yet.

    Returns the number of notifications sent.
    """
    from app.models.completion import CompletionRecord
    from app.models.notification import NotificationLog
    from app.models.schedule import ScheduledSlot
    from app.services.push import broadcast_notification

    own_db = db is None
    if own_db:
        db = _get_db()

    try:
        now = _now()
        window_start = now - timedelta(minutes=5)

        ended_slots = (
            db.query(ScheduledSlot)
            .filter(
                ScheduledSlot.status == "scheduled",
                ScheduledSlot.end_time >= window_start.isoformat(),
                ScheduledSlot.end_time <= now.isoformat(),
            )
            .all()
        )

        recorded_slot_ids = {r.slot_id for r in db.query(CompletionRecord).all()}
        sent = 0

        for slot in ended_slots:
            if slot.id in recorded_slot_ids:
                continue

            already_prompted = db.query(NotificationLog).filter(
                NotificationLog.slot_id == slot.id,
                NotificationLog.notification_type == "end_prompt",
                NotificationLog.status == "sent",
            ).first()
            if already_prompted:
                continue

            title = _resolve_title(slot, db)
            payload = {
                "title": f"How did it go? {title}",
                "body": "Tap to record your progress.",
                "tag": f"end-prompt-slot-{slot.id}",
                "data": {
                    "slot_id": slot.id,
                    "notification_type": "end_prompt",
                },
            }
            broadcast_notification(slot.id, "end_prompt", payload, db)
            sent += 1

        return sent
    finally:
        if own_db:
            db.close()


# ---------------------------------------------------------------------------
# Job 3: Nightly rollover
# ---------------------------------------------------------------------------

def nightly_rollover_job(db: Session | None = None) -> dict:
    """
    Mark all today's unresolved 'scheduled' slots as incomplete and trigger
    rollover for each one.

    Returns a summary dict: {marked: int, rolled_over: int}.
    """
    from app.models.completion import CompletionRecord
    from app.models.schedule import ScheduledSlot
    from app.services.rollover import rollover_slot

    own_db = db is None
    if own_db:
        db = _get_db()

    try:
        now = _now()
        today_str = now.date().isoformat()

        # Slots that started today and are still 'scheduled' (not yet completed/incomplete)
        today_slots = (
            db.query(ScheduledSlot)
            .filter(
                ScheduledSlot.status == "scheduled",
                ScheduledSlot.start_time >= today_str,
                ScheduledSlot.end_time <= now.isoformat(),
            )
            .all()
        )

        recorded_slot_ids = {r.slot_id for r in db.query(CompletionRecord).all()}
        marked = 0
        rolled_over = 0

        for slot in today_slots:
            if slot.id in recorded_slot_ids:
                continue

            slot.status = "incomplete"
            start = datetime.fromisoformat(slot.start_time)
            end = datetime.fromisoformat(slot.end_time)
            remaining_minutes = int((end - start).total_seconds() / 60)

            record = CompletionRecord(
                slot_id=slot.id,
                status="incomplete",
                remaining_minutes=remaining_minutes,
                notes="Auto-marked incomplete by nightly rollover",
            )
            db.add(record)
            db.commit()
            marked += 1

            new_slot = rollover_slot(slot, remaining_minutes, db)
            if new_slot:
                rolled_over += 1

        return {"marked": marked, "rolled_over": rolled_over}
    finally:
        if own_db:
            db.close()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _resolve_title(slot, db: Session) -> str:
    from app.models.task import Task
    from app.models.project import Project

    if slot.slot_type in ("task", "event"):
        task = db.get(Task, slot.ref_id)
        return task.title if task else "Unknown"
    elif slot.slot_type == "project_block":
        project = db.get(Project, slot.ref_id)
        return f"{project.title} (block)" if project else "Unknown"
    return "Unknown"


# ---------------------------------------------------------------------------
# Scheduler registration (called from FastAPI lifespan)
# ---------------------------------------------------------------------------

def register_jobs(scheduler) -> None:
    """Register all 3 jobs with the provided APScheduler instance."""
    scheduler.add_job(reminder_check_job, "interval", minutes=1, id="reminder_check")
    scheduler.add_job(completion_prompt_job, "interval", minutes=1, id="completion_prompt")
    scheduler.add_job(
        nightly_rollover_job,
        "cron",
        hour=23,
        minute=30,
        id="nightly_rollover",
    )

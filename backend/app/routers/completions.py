from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.completion import CompletionRecord
from app.models.schedule import ScheduledSlot
from app.models.task import Task
from app.models.project import Project
from app.schemas.completion import CompletionCreate, CompletionResponse, PendingSlot
from app.services.rollover import rollover_slot

router = APIRouter(prefix="/api/v1/completions", tags=["completions"])


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resolve_title(slot: ScheduledSlot, db: Session) -> str:
    if slot.slot_type in ("task", "event"):
        task = db.get(Task, slot.ref_id)
        return task.title if task else "Unknown"
    elif slot.slot_type == "project_block":
        project = db.get(Project, slot.ref_id)
        return f"{project.title} (block)" if project else "Unknown"
    return "Unknown"


@router.get("/pending", response_model=list[PendingSlot])
def get_pending_completions(db: Session = Depends(get_db)):
    """
    Return slots that have ended but have no completion record.
    'Ended' means end_time <= now.
    """
    now_str = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    recorded_slot_ids = {r.slot_id for r in db.query(CompletionRecord).all()}

    slots = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.status == "scheduled",
            ScheduledSlot.end_time <= now_str,
        )
        .order_by(ScheduledSlot.end_time)
        .all()
    )

    return [
        PendingSlot(
            slot_id=s.id,
            slot_type=s.slot_type,
            ref_id=s.ref_id,
            start_time=s.start_time,
            end_time=s.end_time,
            title=_resolve_title(s, db),
        )
        for s in slots
        if s.id not in recorded_slot_ids
    ]


@router.post("", response_model=CompletionResponse, status_code=201)
def create_completion(body: CompletionCreate, db: Session = Depends(get_db)):
    """
    Record the completion status for a slot.

    - completed: marks slot status=completed, no rollover
    - incomplete: marks slot status=incomplete, rolls over full remaining duration
    - partial: marks slot status=incomplete, rolls over body.remaining_minutes
    """
    slot = db.get(ScheduledSlot, body.slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    existing = db.query(CompletionRecord).filter(CompletionRecord.slot_id == body.slot_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Completion already recorded for this slot")

    if body.status not in ("completed", "incomplete", "partial"):
        raise HTTPException(status_code=422, detail="status must be completed, incomplete, or partial")

    # Calculate remaining minutes for rollover
    rollover_minutes: Optional[int] = None
    if body.status == "incomplete":
        start = datetime.fromisoformat(slot.start_time)
        end = datetime.fromisoformat(slot.end_time)
        rollover_minutes = int((end - start).total_seconds() / 60)
    elif body.status == "partial":
        if body.remaining_minutes is None or body.remaining_minutes <= 0:
            raise HTTPException(
                status_code=422,
                detail="remaining_minutes is required and must be > 0 for partial status",
            )
        rollover_minutes = body.remaining_minutes

    # Update slot status
    if body.status == "completed":
        slot.status = "completed"
    else:
        slot.status = "incomplete"

    # Persist completion record
    record = CompletionRecord(
        slot_id=body.slot_id,
        recorded_at=_now_utc(),
        status=body.status,
        progress_pct=body.progress_pct,
        remaining_minutes=body.remaining_minutes,
        notes=body.notes,
    )
    db.add(record)

    # Update project logged_minutes if applicable
    if slot.slot_type == "project_block" and body.status in ("completed", "partial"):
        project = db.get(Project, slot.ref_id)
        if project:
            start = datetime.fromisoformat(slot.start_time)
            end = datetime.fromisoformat(slot.end_time)
            total_slot_minutes = int((end - start).total_seconds() / 60)
            if body.status == "completed":
                project.logged_minutes += total_slot_minutes
            elif body.status == "partial" and body.progress_pct is not None:
                project.logged_minutes += int(total_slot_minutes * body.progress_pct / 100)

    db.commit()
    db.refresh(record)

    # Trigger rollover if needed
    new_slot_id: Optional[int] = None
    if rollover_minutes and rollover_minutes > 0:
        new_slot = rollover_slot(slot, rollover_minutes, db)
        if new_slot:
            new_slot_id = new_slot.id

    return CompletionResponse(
        id=record.id,
        slot_id=record.slot_id,
        recorded_at=record.recorded_at,
        status=record.status,
        progress_pct=record.progress_pct,
        remaining_minutes=record.remaining_minutes,
        notes=record.notes,
        rollover_slot_id=new_slot_id,
    )


@router.get("", response_model=list[CompletionResponse])
def list_completions(
    date: Optional[str] = None,
    slot_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(CompletionRecord)
    if slot_id is not None:
        query = query.filter(CompletionRecord.slot_id == slot_id)
    if date is not None:
        # Filter by slots that started on the given date
        date_str = date
        next_date_str = (
            datetime.fromisoformat(date_str).date().__add__(
                __import__("datetime").timedelta(days=1)
            )
        ).isoformat()
        slot_ids_for_date = [
            s.id
            for s in db.query(ScheduledSlot)
            .filter(
                ScheduledSlot.start_time >= date_str,
                ScheduledSlot.start_time < next_date_str,
            )
            .all()
        ]
        query = query.filter(CompletionRecord.slot_id.in_(slot_ids_for_date))

    records = query.order_by(CompletionRecord.recorded_at.desc()).all()
    return [
        CompletionResponse(
            id=r.id,
            slot_id=r.slot_id,
            recorded_at=r.recorded_at,
            status=r.status,
            progress_pct=r.progress_pct,
            remaining_minutes=r.remaining_minutes,
            notes=r.notes,
        )
        for r in records
    ]

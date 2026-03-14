"""
Core scheduling engine for TimeMaster.

Key concepts:
- Window: a (start, end) datetime pair representing a free time block
- time_category: 'work' or 'personal' — tasks only land in matching windows
- Slot priority: is_user_set=1 > is_locked=1 > auto-assigned (reschedulable)
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.availability import AvailabilityBlock
from app.models.schedule import ScheduledSlot

# Minimum block size the scheduler will create (minutes)
MIN_BLOCK_MINUTES = 15

# Default windows when no AvailabilityBlock records exist
_DEFAULT_WINDOWS = {
    "work": {
        "weekday": ("09:00", "17:00"),
        "weekend": None,  # No work windows on weekends by default
    },
    "personal": {
        "weekday": ("17:00", "22:00"),
        "weekend": ("08:00", "22:00"),
    },
}


@dataclass
class Window:
    start: datetime
    end: datetime

    @property
    def duration_minutes(self) -> int:
        return int((self.end - self.start).total_seconds() / 60)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _parse_local_time(time_str: str, day: date) -> datetime:
    """Parse HH:MM string on a given date, returning UTC-naive datetime."""
    h, m = map(int, time_str.split(":"))
    return datetime.combine(day, time(h, m))


def _parse_dt(dt_str: str) -> datetime:
    """Parse ISO-8601 datetime string, returning timezone-aware UTC datetime."""
    dt = datetime.fromisoformat(dt_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Free window computation
# ---------------------------------------------------------------------------

def compute_free_windows(
    day: date,
    time_category: str,
    db: Session,
) -> list[Window]:
    """
    Return sorted list of free (start, end) windows for the given day and category.

    Algorithm:
    1. Load AvailabilityBlock records for this day matching window_type=time_category
    2. If none found, use built-in defaults
    3. Subtract all immovable slots (is_user_set=1 OR is_locked=1, status='scheduled')
    4. Return remaining free windows with duration >= 1 minute
    """
    avail_windows = _get_availability_windows(day, time_category, db)
    if not avail_windows:
        return []

    immovable = _get_immovable_slots_for_day(day, db)
    free: list[Window] = []

    for avail in avail_windows:
        occupied = [s for s in immovable if _overlaps(s.start, s.end, avail.start, avail.end)]
        occupied.sort(key=lambda s: s.start)
        cursor = avail.start
        for slot in occupied:
            if cursor < slot.start:
                free.append(Window(cursor, slot.start))
            cursor = max(cursor, slot.end)
        if cursor < avail.end:
            free.append(Window(cursor, avail.end))

    return [w for w in free if w.duration_minutes >= 1]


def _get_availability_windows(day: date, time_category: str, db: Session) -> list[Window]:
    """Load availability windows for a day+category, falling back to defaults."""
    day_of_week = day.weekday()  # 0=Mon … 6=Sun

    blocks = (
        db.query(AvailabilityBlock)
        .filter(
            AvailabilityBlock.window_type == time_category,
            AvailabilityBlock.is_active == 1,
        )
        .filter(
            (AvailabilityBlock.specific_date == day.isoformat())
            | (
                (AvailabilityBlock.specific_date == None)  # noqa: E711
                & (AvailabilityBlock.day_of_week == day_of_week)
            )
        )
        .all()
    )

    if blocks:
        windows = []
        for b in blocks:
            windows.append(Window(
                start=_parse_local_time(b.start_time_local, day),
                end=_parse_local_time(b.end_time_local, day),
            ))
        return windows

    # Fall back to built-in defaults
    is_weekend = day_of_week >= 5
    day_key = "weekend" if is_weekend else "weekday"
    default = _DEFAULT_WINDOWS[time_category][day_key]
    if default is None:
        return []
    return [Window(
        start=_parse_local_time(default[0], day),
        end=_parse_local_time(default[1], day),
    )]


def _get_immovable_slots_for_day(day: date, db: Session) -> list[Window]:
    """Return windows for all immovable (user-set or locked) slots on a given day."""
    day_str = day.isoformat()
    slots = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.status == "scheduled",
            (ScheduledSlot.is_user_set == 1) | (ScheduledSlot.is_locked == 1),
        )
        .all()
    )
    result = []
    for slot in slots:
        start = _parse_dt(slot.start_time)
        end = _parse_dt(slot.end_time)
        # Naive comparison: check if slot date matches
        if start.date() == day or end.date() == day:
            # Convert to naive local (strip tz) for window math
            result.append(Window(
                start=start.replace(tzinfo=None),
                end=end.replace(tzinfo=None),
            ))
    return result


def _overlaps(s1: datetime, e1: datetime, s2: datetime, e2: datetime) -> bool:
    return s1 < e2 and e1 > s2


# ---------------------------------------------------------------------------
# Conflict detection
# ---------------------------------------------------------------------------

def has_conflict(
    start: datetime,
    end: datetime,
    db: Session,
    exclude_slot_id: Optional[int] = None,
) -> Optional[ScheduledSlot]:
    """
    Return the first conflicting slot, or None if no conflict.
    Only considers slots with status='scheduled'.
    """
    # Normalise to ISO strings for comparison
    start_str = start.isoformat() if isinstance(start, datetime) else start
    end_str = end.isoformat() if isinstance(end, datetime) else end

    query = db.query(ScheduledSlot).filter(
        ScheduledSlot.status == "scheduled",
        ScheduledSlot.start_time < end_str,
        ScheduledSlot.end_time > start_str,
    )
    if exclude_slot_id is not None:
        query = query.filter(ScheduledSlot.id != exclude_slot_id)
    return query.first()


# ---------------------------------------------------------------------------
# Slot assignment (Task / Event)
# ---------------------------------------------------------------------------

def assign_slot(
    ref_id: int,
    slot_type: str,
    duration_minutes: int,
    time_category: str,
    db: Session,
    preferred_start: Optional[str] = None,
    search_from: Optional[date] = None,
) -> ScheduledSlot:
    """
    Create and persist a ScheduledSlot for a task or event.

    If preferred_start is given:
    - Check for conflict → raise ConflictError if blocked
    - Check if it falls outside matching time windows → mark out_of_category=1
    - Create is_user_set=1 slot

    If preferred_start is None:
    - Scan free windows of matching time_category from search_from (default: today)
    - Expand search up to 28 days
    - Create is_user_set=0 slot
    """
    if preferred_start is not None:
        start_dt = _parse_dt(preferred_start).replace(tzinfo=None)
        end_dt = start_dt + timedelta(minutes=duration_minutes)
        conflict = has_conflict(start_dt, end_dt, db)
        if conflict:
            raise SlotConflictError(conflict)

        # Check if it falls in the expected time window
        free_windows = compute_free_windows(start_dt.date(), time_category, db)
        in_window = any(
            w.start <= start_dt and end_dt <= w.end
            for w in free_windows
        )
        slot = ScheduledSlot(
            slot_type=slot_type,
            ref_id=ref_id,
            start_time=start_dt.isoformat(),
            end_time=end_dt.isoformat(),
            is_user_set=1,
            is_locked=0,
            out_of_category=0 if in_window else 1,
        )
        db.add(slot)
        db.commit()
        db.refresh(slot)
        return slot

    # Auto-assign: scan free windows
    from_date = search_from or date.today()
    for day_offset in range(28):
        candidate_day = from_date + timedelta(days=day_offset)
        free_windows = compute_free_windows(candidate_day, time_category, db)
        for window in free_windows:
            if window.duration_minutes >= duration_minutes:
                start_dt = window.start
                end_dt = start_dt + timedelta(minutes=duration_minutes)
                # Double-check no conflict (handles edge cases)
                if not has_conflict(start_dt, end_dt, db):
                    slot = ScheduledSlot(
                        slot_type=slot_type,
                        ref_id=ref_id,
                        start_time=start_dt.isoformat(),
                        end_time=end_dt.isoformat(),
                        is_user_set=0,
                        is_locked=0,
                        out_of_category=0,
                    )
                    db.add(slot)
                    db.commit()
                    db.refresh(slot)
                    return slot

    raise NoAvailableSlotError(
        f"No free {time_category} window of {duration_minutes} min found in next 28 days"
    )


# ---------------------------------------------------------------------------
# Project block generation
# ---------------------------------------------------------------------------

def schedule_project_blocks(project, db: Session) -> list[ScheduledSlot]:  # type: ignore[type-arg]
    """
    Generate and persist ScheduledSlot blocks for a project.

    Idempotent: deletes all future unlocked auto-assigned blocks first,
    then re-fills from today to deadline using daily_budget_minutes.
    Returns the list of newly created blocks.
    """
    from app.models.project import Project

    today = date.today()
    deadline = date.fromisoformat(project.deadline)

    # Delete future reschedulable blocks
    _delete_reschedulable_project_blocks(project.id, today, db)

    remaining_minutes = int(project.total_hours * 60) - project.logged_minutes

    # Subtract time already covered by locked future blocks
    locked_blocks = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.slot_type == "project_block",
            ScheduledSlot.ref_id == project.id,
            ScheduledSlot.is_locked == 1,
            ScheduledSlot.status == "scheduled",
        )
        .all()
    )
    for block in locked_blocks:
        start = _parse_dt(block.start_time)
        end = _parse_dt(block.end_time)
        if start.date() >= today:
            remaining_minutes -= int((end - start).total_seconds() / 60)

    if remaining_minutes <= 0:
        return []

    created: list[ScheduledSlot] = []
    minutes_placed = 0

    current_day = today
    while current_day <= deadline and minutes_placed < remaining_minutes:
        free_windows = compute_free_windows(current_day, project.time_category, db)
        day_budget_left = project.daily_budget_minutes

        for window in free_windows:
            if day_budget_left <= 0 or minutes_placed >= remaining_minutes:
                break
            still_needed = remaining_minutes - minutes_placed
            placeable = min(window.duration_minutes, day_budget_left, still_needed)
            if placeable < MIN_BLOCK_MINUTES:
                continue

            start_dt = window.start
            end_dt = start_dt + timedelta(minutes=placeable)

            if has_conflict(start_dt, end_dt, db):
                continue

            slot = ScheduledSlot(
                slot_type="project_block",
                ref_id=project.id,
                start_time=start_dt.isoformat(),
                end_time=end_dt.isoformat(),
                is_user_set=0,
                is_locked=0,
                out_of_category=0,
            )
            db.add(slot)
            db.flush()  # Get the ID without committing
            created.append(slot)
            minutes_placed += placeable
            day_budget_left -= placeable

        current_day += timedelta(days=1)

    db.commit()
    for slot in created:
        db.refresh(slot)

    # Mark project at_risk if we couldn't place all needed time
    if minutes_placed < remaining_minutes:
        project.status = "at_risk"
        db.commit()

    return created


def _delete_reschedulable_project_blocks(project_id: int, from_date: date, db: Session) -> int:
    """Delete future unlocked auto-assigned blocks for a project. Returns count deleted."""
    from_str = from_date.isoformat()
    slots = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.slot_type == "project_block",
            ScheduledSlot.ref_id == project_id,
            ScheduledSlot.is_user_set == 0,
            ScheduledSlot.is_locked == 0,
            ScheduledSlot.status == "scheduled",
            ScheduledSlot.start_time >= from_str,
        )
        .all()
    )
    count = len(slots)
    for slot in slots:
        db.delete(slot)
    db.commit()
    return count


# ---------------------------------------------------------------------------
# Full reschedule pass
# ---------------------------------------------------------------------------

def reschedule_all(from_date: date, db: Session) -> dict:
    """
    Re-assign all reschedulable future slots from from_date onward.

    Priority: tasks/events first (by original date), then project blocks (by deadline).
    Returns summary dict: {rescheduled_count, unplaceable: [slot_info, ...]}.
    """
    from app.models.task import Task
    from app.models.project import Project

    from_str = from_date.isoformat()

    # Collect reschedulable task/event slots
    task_slots = (
        db.query(ScheduledSlot)
        .filter(
            ScheduledSlot.slot_type.in_(["task", "event"]),
            ScheduledSlot.is_user_set == 0,
            ScheduledSlot.is_locked == 0,
            ScheduledSlot.status == "scheduled",
            ScheduledSlot.start_time >= from_str,
        )
        .order_by(ScheduledSlot.start_time)
        .all()
    )

    # Snapshot needed info before deleting
    task_slot_snapshots = [
        {
            "ref_id": s.ref_id,
            "slot_type": s.slot_type,
            "original_date": _parse_dt(s.start_time).date(),
        }
        for s in task_slots
    ]

    # Delete reschedulable task/event slots
    for slot in task_slots:
        db.delete(slot)
    db.commit()

    # Collect affected project IDs (delete their blocks separately via project scheduler)
    project_ids = (
        db.query(ScheduledSlot.ref_id)
        .filter(
            ScheduledSlot.slot_type == "project_block",
            ScheduledSlot.is_user_set == 0,
            ScheduledSlot.is_locked == 0,
            ScheduledSlot.status == "scheduled",
            ScheduledSlot.start_time >= from_str,
        )
        .distinct()
        .all()
    )
    project_ids = [row[0] for row in project_ids]

    placed = 0
    unplaceable = []

    # Re-assign task/event slots
    for snap in task_slot_snapshots:
        task = db.get(Task, snap["ref_id"])
        if not task:
            continue
        try:
            assign_slot(
                ref_id=task.id,
                slot_type=snap["slot_type"],
                duration_minutes=task.duration_minutes,
                time_category=task.time_category,
                db=db,
                search_from=snap["original_date"],
            )
            placed += 1
        except (SlotConflictError, NoAvailableSlotError):
            unplaceable.append({"type": snap["slot_type"], "ref_id": snap["ref_id"]})

    # Re-schedule project blocks
    for project_id in project_ids:
        project = db.get(Project, project_id)
        if project:
            schedule_project_blocks(project, db)
            placed += 1  # Count each project re-scheduled as 1

    return {
        "rescheduled_count": placed,
        "conflicts_resolved": len(task_slot_snapshots) - len(unplaceable),
        "unplaceable": unplaceable,
    }


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class SlotConflictError(Exception):
    def __init__(self, conflicting_slot: ScheduledSlot):
        self.conflicting_slot = conflicting_slot
        super().__init__(
            f"Conflicts with slot {conflicting_slot.id} "
            f"({conflicting_slot.start_time} – {conflicting_slot.end_time})"
        )


class NoAvailableSlotError(Exception):
    pass

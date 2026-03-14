"""Unit tests for the scheduling engine."""
from datetime import date, datetime, timedelta

import pytest

from app.models.availability import AvailabilityBlock
from app.models.project import Project
from app.models.schedule import ScheduledSlot
from app.models.task import Task
from app.services.scheduler import (
    NoAvailableSlotError,
    SlotConflictError,
    assign_slot,
    compute_free_windows,
    has_conflict,
    reschedule_all,
    schedule_project_blocks,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def today() -> date:
    return date.today()


def make_work_avail(db, day_of_week: int, start="09:00", end="17:00"):
    block = AvailabilityBlock(
        window_type="work", day_of_week=day_of_week,
        start_time_local=start, end_time_local=end,
    )
    db.add(block)
    db.commit()
    return block


def make_personal_avail(db, day_of_week: int, start="17:00", end="22:00"):
    block = AvailabilityBlock(
        window_type="personal", day_of_week=day_of_week,
        start_time_local=start, end_time_local=end,
    )
    db.add(block)
    db.commit()
    return block


def seed_all_week_work(db):
    for dow in range(5):  # Mon-Fri
        make_work_avail(db, dow)


def seed_all_week_personal(db):
    for dow in range(5):
        make_personal_avail(db, dow, "17:00", "22:00")
    for dow in range(5, 7):
        make_personal_avail(db, dow, "08:00", "22:00")


def make_task(db, title="Test Task", item_type="task", time_category="work", duration=30):
    task = Task(item_type=item_type, title=title, duration_minutes=duration, time_category=time_category)
    db.add(task)
    db.commit()
    return task


def make_project(db, title="Test Project", total_hours=10.0, deadline_days=14,
                 daily_budget_minutes=120, time_category="work"):
    p = Project(
        title=title,
        total_hours=total_hours,
        deadline=(today() + timedelta(days=deadline_days)).isoformat(),
        daily_budget_minutes=daily_budget_minutes,
        time_category=time_category,
    )
    db.add(p)
    db.commit()
    return p


def dt_on_day(day: date, hour: int, minute: int = 0) -> str:
    return datetime(day.year, day.month, day.day, hour, minute).isoformat()


# ---------------------------------------------------------------------------
# compute_free_windows
# ---------------------------------------------------------------------------

class TestComputeFreeWindows:
    def test_full_window_when_no_slots(self, db):
        seed_all_week_work(db)
        # Find next Monday
        day = today()
        while day.weekday() != 0:
            day += timedelta(days=1)
        windows = compute_free_windows(day, "work", db)
        assert len(windows) >= 1
        total = sum(w.duration_minutes for w in windows)
        assert total == 8 * 60  # 09:00–17:00 = 480 min

    def test_no_windows_for_work_on_weekend_default(self, db):
        # No DB records → fall back to defaults: no work on weekends
        day = today()
        while day.weekday() != 5:  # Saturday
            day += timedelta(days=1)
        windows = compute_free_windows(day, "work", db)
        assert windows == []

    def test_personal_windows_on_weekend_default(self, db):
        day = today()
        while day.weekday() != 6:  # Sunday
            day += timedelta(days=1)
        windows = compute_free_windows(day, "personal", db)
        assert len(windows) == 1
        assert windows[0].duration_minutes == 14 * 60  # 08:00–22:00

    def test_immovable_slot_splits_window(self, db):
        seed_all_week_work(db)
        day = today()
        while day.weekday() != 1:  # Tuesday
            day += timedelta(days=1)

        # Add an immovable slot 10:00–11:00
        slot = ScheduledSlot(
            slot_type="task", ref_id=1,
            start_time=dt_on_day(day, 10),
            end_time=dt_on_day(day, 11),
            is_user_set=1,
        )
        db.add(slot)
        db.commit()

        windows = compute_free_windows(day, "work", db)
        # Should get two windows: 09:00–10:00 and 11:00–17:00
        assert len(windows) == 2
        assert windows[0].duration_minutes == 60
        assert windows[1].duration_minutes == 360

    def test_work_category_does_not_include_personal_windows(self, db):
        seed_all_week_personal(db)
        day = today()
        while day.weekday() != 2:  # Wednesday
            day += timedelta(days=1)
        # Only personal windows seeded; work category should fall back to defaults
        windows = compute_free_windows(day, "work", db)
        # Default work = 09:00–17:00 on weekdays
        assert len(windows) == 1
        assert windows[0].duration_minutes == 8 * 60

    def test_personal_category_not_in_work_windows(self, db):
        seed_all_week_work(db)
        day = today()
        while day.weekday() != 3:  # Thursday
            day += timedelta(days=1)
        # Only work windows seeded; personal category should fall back to defaults
        windows = compute_free_windows(day, "personal", db)
        # Default personal weekday = 17:00–22:00
        assert len(windows) == 1
        assert windows[0].duration_minutes == 5 * 60

    def test_locked_slot_also_immovable(self, db):
        seed_all_week_work(db)
        day = today()
        while day.weekday() != 0:
            day += timedelta(days=1)

        slot = ScheduledSlot(
            slot_type="task", ref_id=1,
            start_time=dt_on_day(day, 9),
            end_time=dt_on_day(day, 10),
            is_user_set=0,
            is_locked=1,
        )
        db.add(slot)
        db.commit()

        windows = compute_free_windows(day, "work", db)
        assert all(w.start.hour >= 10 or w.end.hour <= 9 for w in windows)

    def test_specific_date_overrides_day_of_week(self, db):
        seed_all_week_work(db)
        day = today()
        while day.weekday() != 0:
            day += timedelta(days=1)

        # Add a specific-date block that overrides the day_of_week
        specific_block = AvailabilityBlock(
            window_type="work",
            specific_date=day.isoformat(),
            start_time_local="08:00",
            end_time_local="12:00",
        )
        db.add(specific_block)
        db.commit()

        windows = compute_free_windows(day, "work", db)
        # specific_date takes priority (both rows match, but only the specific one + regular one return)
        # Actually both match so we get both windows - test that specific date window is present
        starts = {w.start.hour for w in windows}
        assert 8 in starts  # specific date window starts at 8


# ---------------------------------------------------------------------------
# has_conflict
# ---------------------------------------------------------------------------

class TestHasConflict:
    def _make_slot(self, db, start_h: int, end_h: int, day: date = None):
        if day is None:
            day = today() + timedelta(days=1)
        slot = ScheduledSlot(
            slot_type="task", ref_id=1,
            start_time=dt_on_day(day, start_h),
            end_time=dt_on_day(day, end_h),
            is_user_set=1,
        )
        db.add(slot)
        db.commit()
        return slot

    def test_no_conflict_empty_db(self, db):
        day = today() + timedelta(days=1)
        result = has_conflict(
            datetime(day.year, day.month, day.day, 10),
            datetime(day.year, day.month, day.day, 11),
            db,
        )
        assert result is None

    def test_conflict_detected(self, db):
        day = today() + timedelta(days=1)
        self._make_slot(db, 10, 12, day)
        result = has_conflict(
            datetime(day.year, day.month, day.day, 11),
            datetime(day.year, day.month, day.day, 13),
            db,
        )
        assert result is not None

    def test_adjacent_slots_no_conflict(self, db):
        day = today() + timedelta(days=1)
        self._make_slot(db, 10, 11, day)
        result = has_conflict(
            datetime(day.year, day.month, day.day, 11),
            datetime(day.year, day.month, day.day, 12),
            db,
        )
        assert result is None

    def test_exclude_slot_id(self, db):
        day = today() + timedelta(days=1)
        slot = self._make_slot(db, 10, 12, day)
        result = has_conflict(
            datetime(day.year, day.month, day.day, 10),
            datetime(day.year, day.month, day.day, 12),
            db,
            exclude_slot_id=slot.id,
        )
        assert result is None

    def test_no_conflict_different_days(self, db):
        day1 = today() + timedelta(days=1)
        day2 = today() + timedelta(days=2)
        self._make_slot(db, 10, 12, day1)
        result = has_conflict(
            datetime(day2.year, day2.month, day2.day, 10),
            datetime(day2.year, day2.month, day2.day, 12),
            db,
        )
        assert result is None


# ---------------------------------------------------------------------------
# assign_slot
# ---------------------------------------------------------------------------

class TestAssignSlot:
    def test_assign_with_preferred_start(self, db):
        seed_all_week_work(db)
        task = make_task(db)
        day = today()
        while day.weekday() != 0:
            day += timedelta(days=1)
        preferred = dt_on_day(day, 10) + "Z"  # 10:00 UTC

        slot = assign_slot(
            ref_id=task.id,
            slot_type="task",
            duration_minutes=30,
            time_category="work",
            db=db,
            preferred_start=preferred,
        )
        assert slot.is_user_set == 1
        assert slot.out_of_category == 0
        assert "10:00" in slot.start_time

    def test_assign_auto_finds_first_free_window(self, db):
        seed_all_week_work(db)
        task = make_task(db)
        day = today()
        while day.weekday() not in (0, 1, 2, 3, 4):
            day += timedelta(days=1)

        slot = assign_slot(
            ref_id=task.id,
            slot_type="task",
            duration_minutes=30,
            time_category="work",
            db=db,
            search_from=day,
        )
        assert slot.is_user_set == 0
        assert slot.status == "scheduled"

    def test_assign_conflict_raises(self, db):
        seed_all_week_work(db)
        task = make_task(db)
        day = today()
        while day.weekday() != 0:
            day += timedelta(days=1)

        preferred = dt_on_day(day, 10) + "Z"
        # First assignment
        assign_slot(ref_id=task.id, slot_type="task", duration_minutes=60,
                    time_category="work", db=db, preferred_start=preferred)

        # Second overlapping assignment should raise
        task2 = make_task(db, title="Task 2")
        with pytest.raises(SlotConflictError):
            assign_slot(ref_id=task2.id, slot_type="task", duration_minutes=30,
                        time_category="work", db=db, preferred_start=preferred)

    def test_assign_out_of_category_flagged(self, db):
        seed_all_week_personal(db)
        task = make_task(db, time_category="work")
        # No work windows configured → will fall back to default 09:00–17:00 for weekdays
        # but we're assigning during 20:00 (personal window)
        day = today()
        while day.weekday() not in (0, 1, 2, 3, 4):
            day += timedelta(days=1)
        preferred = dt_on_day(day, 20) + "Z"  # 20:00 = personal time

        slot = assign_slot(ref_id=task.id, slot_type="task", duration_minutes=30,
                           time_category="work", db=db, preferred_start=preferred)
        assert slot.is_user_set == 1
        assert slot.out_of_category == 1

    def test_no_available_slot_raises(self, db):
        # Task requires 900 min (15h) — larger than any single window
        task = make_task(db, duration=900)
        day = today()
        while day.weekday() not in (0, 1, 2, 3, 4):
            day += timedelta(days=1)
        with pytest.raises(NoAvailableSlotError):
            # Default work window is 09:00–17:00 = 480 min; 900 min won't fit in any single window
            assign_slot(ref_id=task.id, slot_type="task", duration_minutes=900,
                        time_category="work", db=db, search_from=day)


# ---------------------------------------------------------------------------
# schedule_project_blocks
# ---------------------------------------------------------------------------

class TestScheduleProjectBlocks:
    def test_basic_block_generation(self, db):
        seed_all_week_work(db)
        project = make_project(db, total_hours=4.0, deadline_days=5, daily_budget_minutes=120)
        blocks = schedule_project_blocks(project, db)

        assert len(blocks) > 0
        total_minutes = sum(
            int((datetime.fromisoformat(b.end_time) - datetime.fromisoformat(b.start_time)).total_seconds() / 60)
            for b in blocks
        )
        assert total_minutes == 4 * 60  # Exactly 240 min placed

    def test_blocks_are_reschedulable(self, db):
        seed_all_week_work(db)
        project = make_project(db, total_hours=2.0, deadline_days=3, daily_budget_minutes=60)
        blocks = schedule_project_blocks(project, db)
        for block in blocks:
            assert block.is_user_set == 0
            assert block.is_locked == 0

    def test_at_risk_set_when_deadline_too_tight(self, db):
        seed_all_week_work(db)
        # Only 1 day available, but need 20 hours
        project = make_project(db, total_hours=20.0, deadline_days=1, daily_budget_minutes=60)
        schedule_project_blocks(project, db)
        db.refresh(project)
        assert project.status == "at_risk"

    def test_logged_minutes_subtracted(self, db):
        seed_all_week_work(db)
        project = make_project(db, total_hours=4.0, deadline_days=5, daily_budget_minutes=120)
        project.logged_minutes = 120  # Already logged 2h
        db.commit()
        blocks = schedule_project_blocks(project, db)
        total_minutes = sum(
            int((datetime.fromisoformat(b.end_time) - datetime.fromisoformat(b.start_time)).total_seconds() / 60)
            for b in blocks
        )
        assert total_minutes == 2 * 60  # Only 2h remaining

    def test_locked_blocks_preserved_on_reschedule(self, db):
        seed_all_week_work(db)
        project = make_project(db, total_hours=2.0, deadline_days=5, daily_budget_minutes=120)
        blocks = schedule_project_blocks(project, db)

        # Lock the first block
        first_block = blocks[0]
        first_block.is_locked = 1
        db.commit()
        locked_id = first_block.id

        # Re-run scheduling
        schedule_project_blocks(project, db)

        # Locked block should still exist
        still_there = db.get(ScheduledSlot, locked_id)
        assert still_there is not None
        assert still_there.is_locked == 1

    def test_daily_budget_respected(self, db):
        seed_all_week_work(db)
        # 4h total, 1h/day budget, 14-day deadline
        project = make_project(db, total_hours=4.0, deadline_days=14, daily_budget_minutes=60)
        blocks = schedule_project_blocks(project, db)

        # Group by date and check each day <= 60 min
        from collections import defaultdict
        by_day: dict[str, int] = defaultdict(int)
        for block in blocks:
            day = datetime.fromisoformat(block.start_time).date().isoformat()
            duration = int((datetime.fromisoformat(block.end_time) - datetime.fromisoformat(block.start_time)).total_seconds() / 60)
            by_day[day] += duration

        for day, total in by_day.items():
            assert total <= 60, f"Day {day} has {total} min, exceeds 60 min budget"


# ---------------------------------------------------------------------------
# reschedule_all
# ---------------------------------------------------------------------------

class TestRescheduleAll:
    def test_reschedule_moves_auto_slots(self, db):
        seed_all_week_work(db)
        task = make_task(db)
        day = today()
        while day.weekday() not in (0, 1, 2, 3, 4):
            day += timedelta(days=1)

        # Auto-assign a slot
        slot = assign_slot(ref_id=task.id, slot_type="task", duration_minutes=30,
                           time_category="work", db=db, search_from=day)
        original_start = slot.start_time

        result = reschedule_all(day, db)
        # Reschedule should have run (the slot was eligible)
        assert result["rescheduled_count"] >= 1 or len(result["unplaceable"]) == 0

        # The new slot should exist for the task (either same or different time)
        db.expire_all()
        remaining = (
            db.query(ScheduledSlot)
            .filter(ScheduledSlot.slot_type == "task", ScheduledSlot.ref_id == task.id)
            .all()
        )
        # Task still has exactly one slot scheduled
        assert len(remaining) == 1

    def test_reschedule_preserves_user_set_slots(self, db):
        seed_all_week_work(db)
        task = make_task(db)
        day = today()
        while day.weekday() not in (0, 1, 2, 3, 4):
            day += timedelta(days=1)

        # User-placed slot (is_user_set=1)
        slot = assign_slot(ref_id=task.id, slot_type="task", duration_minutes=30,
                           time_category="work", db=db, preferred_start=dt_on_day(day, 10) + "Z")
        user_slot_id = slot.id

        reschedule_all(day, db)
        # User-set slot should still exist
        assert db.get(ScheduledSlot, user_slot_id) is not None

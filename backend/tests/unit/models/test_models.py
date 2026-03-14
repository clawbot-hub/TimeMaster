"""Unit tests for ORM model constraints and relationships."""
import pytest
from sqlalchemy.exc import IntegrityError

from app.models import (
    AvailabilityBlock,
    CompletionRecord,
    NotificationLog,
    Project,
    PushSubscription,
    ScheduledSlot,
    Task,
)
from tests.factories import future_date, future_dt, utcnow


# ---------------------------------------------------------------------------
# Task model
# ---------------------------------------------------------------------------

class TestTaskModel:
    def test_create_task(self, db):
        task = Task(
            item_type="task",
            title="Buy groceries",
            duration_minutes=30,
            time_category="personal",
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        assert task.id is not None
        assert task.color_hex == "#4A90E2"
        assert task.reminder_minutes == 15

    def test_create_event(self, db):
        task = Task(item_type="event", title="Hiking", duration_minutes=180, time_category="personal")
        db.add(task)
        db.commit()
        assert task.id is not None

    def test_invalid_item_type(self, db):
        db.add(Task(item_type="invalid", title="X", duration_minutes=30, time_category="work"))
        with pytest.raises(IntegrityError):
            db.commit()

    def test_invalid_time_category(self, db):
        db.add(Task(item_type="task", title="X", duration_minutes=30, time_category="leisure"))
        with pytest.raises(IntegrityError):
            db.commit()


# ---------------------------------------------------------------------------
# Project model
# ---------------------------------------------------------------------------

class TestProjectModel:
    def test_create_project(self, db):
        p = Project(
            title="Interview Prep",
            total_hours=40.0,
            deadline=future_date(14),
            daily_budget_minutes=120,
            time_category="work",
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        assert p.id is not None
        assert p.logged_minutes == 0
        assert p.status == "active"

    def test_invalid_status(self, db):
        p = Project(
            title="X",
            total_hours=10,
            deadline=future_date(7),
            daily_budget_minutes=60,
            time_category="work",
            status="unknown",
        )
        db.add(p)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_invalid_time_category(self, db):
        p = Project(
            title="X",
            total_hours=10,
            deadline=future_date(7),
            daily_budget_minutes=60,
            time_category="leisure",
        )
        db.add(p)
        with pytest.raises(IntegrityError):
            db.commit()


# ---------------------------------------------------------------------------
# ScheduledSlot model
# ---------------------------------------------------------------------------

class TestScheduledSlotModel:
    def _make_slot(self, db, slot_type="task", ref_id=1, offset_h=1):
        slot = ScheduledSlot(
            slot_type=slot_type,
            ref_id=ref_id,
            start_time=future_dt(offset_h),
            end_time=future_dt(offset_h + 1),
        )
        db.add(slot)
        db.commit()
        db.refresh(slot)
        return slot

    def test_create_slot_defaults(self, db):
        slot = self._make_slot(db)
        assert slot.is_user_set == 0
        assert slot.is_locked == 0
        assert slot.out_of_category == 0
        assert slot.status == "scheduled"

    def test_invalid_slot_type(self, db):
        db.add(ScheduledSlot(
            slot_type="bad_type", ref_id=1,
            start_time=future_dt(1), end_time=future_dt(2),
        ))
        with pytest.raises(IntegrityError):
            db.commit()

    def test_invalid_status(self, db):
        db.add(ScheduledSlot(
            slot_type="task", ref_id=1,
            start_time=future_dt(1), end_time=future_dt(2),
            status="done",
        ))
        with pytest.raises(IntegrityError):
            db.commit()

    def test_cascade_delete_slot_removes_completion(self, db):
        slot = self._make_slot(db)
        completion = CompletionRecord(slot_id=slot.id, status="completed", progress_pct=100)
        db.add(completion)
        db.commit()

        db.delete(slot)
        db.commit()

        remaining = db.query(CompletionRecord).filter_by(slot_id=slot.id).first()
        assert remaining is None


# ---------------------------------------------------------------------------
# CompletionRecord model
# ---------------------------------------------------------------------------

class TestCompletionRecordModel:
    def _make_slot(self, db):
        slot = ScheduledSlot(
            slot_type="task", ref_id=1,
            start_time=future_dt(1), end_time=future_dt(2),
        )
        db.add(slot)
        db.commit()
        return slot

    def test_completion_unique_per_slot(self, db):
        slot = self._make_slot(db)
        db.add(CompletionRecord(slot_id=slot.id, status="completed"))
        db.commit()

        db.add(CompletionRecord(slot_id=slot.id, status="incomplete"))
        with pytest.raises(IntegrityError):
            db.commit()

    def test_invalid_status(self, db):
        slot = self._make_slot(db)
        db.add(CompletionRecord(slot_id=slot.id, status="bad"))
        with pytest.raises(IntegrityError):
            db.commit()

    def test_progress_pct_out_of_range(self, db):
        slot = self._make_slot(db)
        db.add(CompletionRecord(slot_id=slot.id, status="partial", progress_pct=150))
        with pytest.raises(IntegrityError):
            db.commit()


# ---------------------------------------------------------------------------
# PushSubscription model
# ---------------------------------------------------------------------------

class TestPushSubscriptionModel:
    def test_create_subscription(self, db):
        sub = PushSubscription(endpoint="https://example.com/push/1", p256dh="abc", auth="xyz")
        db.add(sub)
        db.commit()
        db.refresh(sub)
        assert sub.is_active == 1

    def test_endpoint_unique(self, db):
        db.add(PushSubscription(endpoint="https://example.com/push/1", p256dh="a", auth="b"))
        db.commit()
        db.add(PushSubscription(endpoint="https://example.com/push/1", p256dh="c", auth="d"))
        with pytest.raises(IntegrityError):
            db.commit()


# ---------------------------------------------------------------------------
# AvailabilityBlock model
# ---------------------------------------------------------------------------

class TestAvailabilityBlockModel:
    def test_create_work_window(self, db):
        block = AvailabilityBlock(
            window_type="work",
            day_of_week=0,
            start_time_local="09:00",
            end_time_local="17:00",
        )
        db.add(block)
        db.commit()
        db.refresh(block)
        assert block.id is not None
        assert block.is_active == 1

    def test_invalid_window_type(self, db):
        db.add(AvailabilityBlock(
            window_type="leisure", day_of_week=0,
            start_time_local="09:00", end_time_local="17:00",
        ))
        with pytest.raises(IntegrityError):
            db.commit()

    def test_invalid_day_of_week(self, db):
        db.add(AvailabilityBlock(
            window_type="work", day_of_week=7,
            start_time_local="09:00", end_time_local="17:00",
        ))
        with pytest.raises(IntegrityError):
            db.commit()

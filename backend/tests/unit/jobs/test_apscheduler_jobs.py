"""Unit tests for app/jobs/apscheduler_jobs.py."""
from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from app.models.availability import AvailabilityBlock
from app.models.completion import CompletionRecord
from app.models.notification import NotificationLog, PushSubscription
from app.models.schedule import ScheduledSlot
from app.models.task import Task


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.utcnow()


def _make_task(db, title="Task", duration=30, time_category="work") -> Task:
    task = Task(item_type="task", title=title, duration_minutes=duration, time_category=time_category)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def _make_slot(db, task: Task, start: datetime, end: datetime, status="scheduled") -> ScheduledSlot:
    slot = ScheduledSlot(
        slot_type="task",
        ref_id=task.id,
        start_time=start.isoformat(),
        end_time=end.isoformat(),
        is_user_set=0,
        is_locked=0,
        out_of_category=0,
        status=status,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


def _make_subscription(db, endpoint="https://fcm.example.com/test") -> PushSubscription:
    sub = PushSubscription(endpoint=endpoint, p256dh="key", auth="auth", is_active=1)
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


def _seed_work_availability(db):
    for dow in range(5):
        db.add(AvailabilityBlock(
            window_type="work", day_of_week=dow,
            start_time_local="09:00", end_time_local="17:00", is_active=1,
        ))
    db.commit()


# ---------------------------------------------------------------------------
# Job 1: reminder_check
# ---------------------------------------------------------------------------

class TestReminderCheckJob:
    def test_sends_reminder_for_upcoming_slot(self, db):
        from app.jobs.apscheduler_jobs import reminder_check_job
        task = _make_task(db)
        now = _now()
        slot = _make_slot(db, task, start=now + timedelta(minutes=10), end=now + timedelta(minutes=40))
        _make_subscription(db)

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            sent = reminder_check_job(db=db)

        assert sent == 1

    def test_skips_slot_already_reminded(self, db):
        from app.jobs.apscheduler_jobs import reminder_check_job
        task = _make_task(db)
        sub = _make_subscription(db)
        now = _now()
        slot = _make_slot(db, task, start=now + timedelta(minutes=10), end=now + timedelta(minutes=40))

        # Pre-create reminder log
        log = NotificationLog(
            subscription_id=sub.id,
            slot_id=slot.id,
            notification_type="reminder",
            payload="{}",
            status="sent",
        )
        db.add(log)
        db.commit()

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            sent = reminder_check_job(db=db)

        assert sent == 0

    def test_skips_slots_outside_window(self, db):
        from app.jobs.apscheduler_jobs import reminder_check_job
        task = _make_task(db)
        now = _now()
        # Slot starts in 60 min — outside the 15-min window
        _make_slot(db, task, start=now + timedelta(minutes=60), end=now + timedelta(minutes=90))
        _make_subscription(db)

        with patch("app.services.push.send_push") as mock_send:
            sent = reminder_check_job(db=db)

        assert sent == 0

    def test_skips_completed_slots(self, db):
        from app.jobs.apscheduler_jobs import reminder_check_job
        task = _make_task(db)
        now = _now()
        _make_slot(db, task, start=now + timedelta(minutes=5), end=now + timedelta(minutes=35), status="completed")

        sent = reminder_check_job(db=db)
        assert sent == 0


# ---------------------------------------------------------------------------
# Job 2: completion_prompt
# ---------------------------------------------------------------------------

class TestCompletionPromptJob:
    def test_prompts_for_recently_ended_slot(self, db):
        from app.jobs.apscheduler_jobs import completion_prompt_job
        task = _make_task(db)
        now = _now()
        # Slot ended 2 min ago
        slot = _make_slot(db, task, start=now - timedelta(minutes=32), end=now - timedelta(minutes=2))
        _make_subscription(db)

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            sent = completion_prompt_job(db=db)

        assert sent == 1

    def test_skips_slot_with_existing_completion(self, db):
        from app.jobs.apscheduler_jobs import completion_prompt_job
        task = _make_task(db)
        now = _now()
        slot = _make_slot(db, task, start=now - timedelta(minutes=32), end=now - timedelta(minutes=2))

        record = CompletionRecord(slot_id=slot.id, status="completed")
        db.add(record)
        db.commit()

        sent = completion_prompt_job(db=db)
        assert sent == 0

    def test_skips_slot_already_prompted(self, db):
        from app.jobs.apscheduler_jobs import completion_prompt_job
        task = _make_task(db)
        sub = _make_subscription(db)
        now = _now()
        slot = _make_slot(db, task, start=now - timedelta(minutes=32), end=now - timedelta(minutes=2))

        log = NotificationLog(
            subscription_id=sub.id,
            slot_id=slot.id,
            notification_type="end_prompt",
            payload="{}",
            status="sent",
        )
        db.add(log)
        db.commit()

        with patch("app.services.push.send_push") as mock_send:
            sent = completion_prompt_job(db=db)

        assert sent == 0

    def test_skips_slot_ended_more_than_5_min_ago(self, db):
        from app.jobs.apscheduler_jobs import completion_prompt_job
        task = _make_task(db)
        now = _now()
        # Ended 10 minutes ago — outside the 5-min window
        _make_slot(db, task, start=now - timedelta(minutes=40), end=now - timedelta(minutes=10))

        sent = completion_prompt_job(db=db)
        assert sent == 0


# ---------------------------------------------------------------------------
# Job 3: nightly_rollover
# ---------------------------------------------------------------------------

class TestNightlyRolloverJob:
    def test_marks_unresolved_slots_incomplete(self, db):
        _seed_work_availability(db)
        task = _make_task(db)
        now = _now()
        slot = _make_slot(
            db, task,
            start=now - timedelta(hours=2),
            end=now - timedelta(hours=1),
        )

        from app.jobs.apscheduler_jobs import nightly_rollover_job
        result = nightly_rollover_job(db=db)

        assert result["marked"] == 1
        db.expire_all()
        updated = db.get(ScheduledSlot, slot.id)
        assert updated.status == "incomplete"

    def test_creates_completion_record(self, db):
        _seed_work_availability(db)
        task = _make_task(db)
        now = _now()
        slot = _make_slot(
            db, task,
            start=now - timedelta(hours=2),
            end=now - timedelta(hours=1),
        )

        from app.jobs.apscheduler_jobs import nightly_rollover_job
        nightly_rollover_job(db=db)

        record = db.query(CompletionRecord).filter(CompletionRecord.slot_id == slot.id).first()
        assert record is not None
        assert record.status == "incomplete"

    def test_skips_already_recorded_slot(self, db):
        _seed_work_availability(db)
        task = _make_task(db)
        now = _now()
        slot = _make_slot(
            db, task,
            start=now - timedelta(hours=2),
            end=now - timedelta(hours=1),
        )
        record = CompletionRecord(slot_id=slot.id, status="completed")
        db.add(record)
        db.commit()

        from app.jobs.apscheduler_jobs import nightly_rollover_job
        result = nightly_rollover_job(db=db)
        assert result["marked"] == 0

    def test_skips_future_slots(self, db):
        _seed_work_availability(db)
        task = _make_task(db)
        now = _now()
        _make_slot(
            db, task,
            start=now + timedelta(hours=1),
            end=now + timedelta(hours=2),
        )

        from app.jobs.apscheduler_jobs import nightly_rollover_job
        result = nightly_rollover_job(db=db)
        assert result["marked"] == 0

    def test_rollover_creates_new_slot(self, db):
        _seed_work_availability(db)
        task = _make_task(db, duration=30)
        now = _now()
        _make_slot(
            db, task,
            start=now - timedelta(hours=2),
            end=now - timedelta(hours=2) + timedelta(minutes=30),
        )

        from app.jobs.apscheduler_jobs import nightly_rollover_job
        result = nightly_rollover_job(db=db)

        assert result["rolled_over"] == 1

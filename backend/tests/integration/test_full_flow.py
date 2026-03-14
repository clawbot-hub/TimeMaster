"""
Integration test: full end-to-end flow.

Scenario:
1. Seed work availability (Mon–Fri 09:00–17:00)
2. Create a work project (2h total, 14-day deadline, 1h/day budget)
3. View week → verify blocks appear
4. Complete one block as partial (50% done, 30 min remaining)
5. Verify rollover created a new slot
6. Verify dashboard shows updated progress
7. Create a task with preferred_start → lock it → run reschedule → verify it stays
8. Skip a slot → verify status=skipped
"""
from datetime import date, datetime, timedelta
from unittest.mock import patch


def _next_weekday(offset=1) -> str:
    d = date.today() + timedelta(days=offset)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


def _past_slot_times():
    """Return (start, end) strings for a slot that ended 1 hour ago."""
    now = datetime.utcnow()
    start = now - timedelta(hours=2)
    end = now - timedelta(hours=1)
    return start.isoformat(), end.isoformat()


class TestFullFlow:
    def test_create_project_and_view_week(self, client):
        # 1. Seed availability
        for dow in range(5):
            r = client.post("/api/v1/availability", json={
                "window_type": "work", "day_of_week": dow,
                "start_time_local": "09:00", "end_time_local": "17:00",
            })
            assert r.status_code == 201

        # 2. Create project
        r = client.post("/api/v1/projects", json={
            "title": "Interview Prep",
            "total_hours": 2.0,
            "deadline": _next_weekday(14),
            "daily_budget_minutes": 60,
            "time_category": "work",
        })
        assert r.status_code == 201
        project = r.json()
        assert project["title"] == "Interview Prep"
        assert len(project["scheduled_blocks"]) > 0

        # 3. View week starting from today → blocks visible
        r = client.get(f"/api/v1/schedule/week?week_start={date.today().isoformat()}")
        assert r.status_code == 200
        days = r.json()["days"]
        total_slots = sum(len(d["slots"]) for d in days)
        assert total_slots >= 1

    def test_partial_completion_creates_rollover(self, client, db):
        from app.models.schedule import ScheduledSlot

        # Seed availability
        for dow in range(5):
            client.post("/api/v1/availability", json={
                "window_type": "work", "day_of_week": dow,
                "start_time_local": "09:00", "end_time_local": "17:00",
            })

        # Create a task (not a project) so rollover creates a new task slot
        wd = date.today() + timedelta(days=1)
        while wd.weekday() >= 5:
            wd += timedelta(days=1)
        preferred = datetime(wd.year, wd.month, wd.day, 9, 0).isoformat() + "Z"
        r = client.post("/api/v1/tasks", json={
            "item_type": "task",
            "title": "Rollover Task",
            "duration_minutes": 60,
            "time_category": "work",
            "preferred_start": preferred,
        })
        assert r.status_code == 201
        slot_id = r.json()["slot"]["id"]

        # Move slot to the past so it registers as ended
        start_str, end_str = _past_slot_times()
        slot = db.get(ScheduledSlot, slot_id)
        slot.start_time = start_str
        slot.end_time = end_str
        db.commit()

        # Record partial completion
        r = client.post("/api/v1/completions", json={
            "slot_id": slot_id,
            "status": "partial",
            "progress_pct": 50,
            "remaining_minutes": 30,
        })
        assert r.status_code == 201
        data = r.json()
        assert data["rollover_slot_id"] is not None

        # Check new slot is 30 min long
        db.expire_all()
        new_slot = db.get(ScheduledSlot, data["rollover_slot_id"])
        assert new_slot is not None
        start = datetime.fromisoformat(new_slot.start_time)
        end = datetime.fromisoformat(new_slot.end_time)
        assert int((end - start).total_seconds() / 60) == 30

    def test_dashboard_progress_after_completion(self, client, db):
        from app.models.schedule import ScheduledSlot

        for dow in range(5):
            client.post("/api/v1/availability", json={
                "window_type": "work", "day_of_week": dow,
                "start_time_local": "09:00", "end_time_local": "17:00",
            })
        r = client.post("/api/v1/projects", json={
            "title": "Dashboard Test",
            "total_hours": 2.0,
            "deadline": _next_weekday(14),
            "daily_budget_minutes": 60,
            "time_category": "work",
        })
        project = r.json()
        project_id = project["id"]
        block = project["scheduled_blocks"][0]
        slot_id = block["id"]

        # Initially zero progress
        dashboard = client.get(f"/api/v1/projects/{project_id}/dashboard").json()
        assert dashboard["progress_pct"] == 0.0

        # Mark one 60-min block as completed (manually update logged_minutes)
        from app.models.project import Project as ProjectModel
        p = db.get(ProjectModel, project_id)
        p.logged_minutes = 60
        db.commit()

        dashboard = client.get(f"/api/v1/projects/{project_id}/dashboard").json()
        assert dashboard["progress_pct"] == 50.0

    def test_lock_slot_survives_reschedule(self, client):
        for dow in range(5):
            client.post("/api/v1/availability", json={
                "window_type": "work", "day_of_week": dow,
                "start_time_local": "09:00", "end_time_local": "17:00",
            })

        # Create task with specific preferred_start
        preferred = datetime(
            date.today().year,
            date.today().month,
            date.today().day,
        )
        wd = date.today()
        while wd.weekday() >= 5:
            wd += timedelta(days=1)
        wd += timedelta(days=1)
        while wd.weekday() >= 5:
            wd += timedelta(days=1)
        preferred_str = datetime(wd.year, wd.month, wd.day, 14, 0).isoformat() + "Z"

        task_r = client.post("/api/v1/tasks", json={
            "item_type": "task",
            "title": "Locked Task",
            "duration_minutes": 30,
            "time_category": "work",
            "preferred_start": preferred_str,
        })
        assert task_r.status_code == 201
        slot_id = task_r.json()["slot"]["id"]
        original_start = task_r.json()["slot"]["start_time"]

        # Lock it
        r = client.post(f"/api/v1/schedule/slots/{slot_id}/lock")
        assert r.json()["is_locked"] == 1

        # Reschedule
        client.post("/api/v1/schedule/reschedule")

        # Verify slot still exists at same time
        day_r = client.get(f"/api/v1/schedule/day?date={original_start[:10]}").json()
        slot_ids = [s["slot_id"] for s in day_r["slots"]]
        assert slot_id in slot_ids

    def test_skip_slot(self, client):
        for dow in range(5):
            client.post("/api/v1/availability", json={
                "window_type": "work", "day_of_week": dow,
                "start_time_local": "09:00", "end_time_local": "17:00",
            })
        task_r = client.post("/api/v1/tasks", json={
            "item_type": "task",
            "title": "Skip Me",
            "duration_minutes": 30,
            "time_category": "work",
        })
        slot_id = task_r.json()["slot"]["id"]

        r = client.post(f"/api/v1/schedule/slots/{slot_id}/skip")
        assert r.status_code == 200
        assert r.json()["status"] == "skipped"

    def test_conflict_detection_end_to_end(self, client):
        for dow in range(5):
            client.post("/api/v1/availability", json={
                "window_type": "work", "day_of_week": dow,
                "start_time_local": "09:00", "end_time_local": "17:00",
            })

        wd = date.today() + timedelta(days=1)
        while wd.weekday() >= 5:
            wd += timedelta(days=1)
        preferred = datetime(wd.year, wd.month, wd.day, 10, 0).isoformat() + "Z"

        # Place task A at 10:00 (60 min)
        r_a = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Task A",
            "duration_minutes": 60, "time_category": "work",
            "preferred_start": preferred,
        })
        assert r_a.status_code == 201

        # Place task B at same 10:00 → conflict
        r_b = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Task B",
            "duration_minutes": 30, "time_category": "work",
            "preferred_start": preferred,
        })
        assert r_b.status_code == 409

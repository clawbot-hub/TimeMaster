"""API tests for /api/v1/schedule endpoints."""
from datetime import date, datetime, timedelta


def future_date(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def next_weekday(offset: int = 1) -> str:
    d = date.today() + timedelta(days=offset)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return datetime(d.year, d.month, d.day, 10, 0).isoformat() + "Z"


def next_weekday_date(offset: int = 1) -> str:
    d = date.today() + timedelta(days=offset)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


def seed_work_week(client):
    for dow in range(5):
        client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": dow,
            "start_time_local": "09:00", "end_time_local": "17:00",
        })


def create_task(client, title="Test Task", preferred_start=None, duration=30):
    body = {
        "item_type": "task",
        "title": title,
        "duration_minutes": duration,
        "time_category": "work",
    }
    if preferred_start:
        body["preferred_start"] = preferred_start
    return client.post("/api/v1/tasks", json=body).json()


# ---------------------------------------------------------------------------
# Day schedule
# ---------------------------------------------------------------------------

class TestDaySchedule:
    def test_empty_day(self, client):
        response = client.get(f"/api/v1/schedule/day?date={future_date(1)}")
        assert response.status_code == 200
        data = response.json()
        assert data["slots"] == []

    def test_day_with_task(self, client):
        seed_work_week(client)
        preferred = next_weekday()
        create_task(client, preferred_start=preferred)
        date_str = preferred[:10]
        response = client.get(f"/api/v1/schedule/day?date={date_str}")
        assert response.status_code == 200
        assert len(response.json()["slots"]) == 1

    def test_day_schedule_includes_title(self, client):
        seed_work_week(client)
        create_task(client, title="Special Task", preferred_start=next_weekday())
        date_str = next_weekday()[:10]
        slots = client.get(f"/api/v1/schedule/day?date={date_str}").json()["slots"]
        assert slots[0]["title"] == "Special Task"

    def test_default_date_is_today(self, client):
        response = client.get("/api/v1/schedule/day")
        assert response.status_code == 200
        assert response.json()["date"] == date.today().isoformat()


# ---------------------------------------------------------------------------
# Week schedule
# ---------------------------------------------------------------------------

class TestWeekSchedule:
    def test_week_has_7_days(self, client):
        response = client.get("/api/v1/schedule/week")
        assert response.status_code == 200
        assert len(response.json()["days"]) == 7

    def test_week_default_starts_monday(self, client):
        response = client.get("/api/v1/schedule/week")
        week_start = response.json()["week_start"]
        start_date = date.fromisoformat(week_start)
        assert start_date.weekday() == 0  # Monday

    def test_week_custom_start(self, client):
        start = future_date(0)
        response = client.get(f"/api/v1/schedule/week?week_start={start}")
        assert response.status_code == 200
        assert response.json()["week_start"] == start


# ---------------------------------------------------------------------------
# Lock / Unlock
# ---------------------------------------------------------------------------

class TestLockUnlock:
    def test_lock_slot(self, client):
        seed_work_week(client)
        task = create_task(client)
        slot_id = task["slot"]["id"]

        response = client.post(f"/api/v1/schedule/slots/{slot_id}/lock")
        assert response.status_code == 200
        assert response.json()["is_locked"] == 1

    def test_lock_not_found(self, client):
        response = client.post("/api/v1/schedule/slots/9999/lock")
        assert response.status_code == 404

    def test_unlock_slot(self, client):
        seed_work_week(client)
        task = create_task(client)
        slot_id = task["slot"]["id"]

        client.post(f"/api/v1/schedule/slots/{slot_id}/lock")
        response = client.delete(f"/api/v1/schedule/slots/{slot_id}/lock")
        assert response.status_code == 200
        assert response.json()["is_locked"] == 0

    def test_locked_slot_survives_reschedule(self, client):
        seed_work_week(client)
        task = create_task(client)
        slot_id = task["slot"]["id"]
        original_start = task["slot"]["start_time"]

        client.post(f"/api/v1/schedule/slots/{slot_id}/lock")
        client.post("/api/v1/schedule/reschedule")

        day_response = client.get(f"/api/v1/schedule/day?date={original_start[:10]}").json()
        slot_ids = [s["slot_id"] for s in day_response["slots"]]
        assert slot_id in slot_ids


# ---------------------------------------------------------------------------
# Move slot
# ---------------------------------------------------------------------------

class TestMoveSlot:
    def test_move_to_free_slot(self, client):
        seed_work_week(client)
        task = create_task(client)
        slot_id = task["slot"]["id"]

        # Move to next weekday at 14:00
        new_day = next_weekday(2)
        response = client.patch(
            f"/api/v1/schedule/slots/{slot_id}/move",
            json={"new_start_time": new_day},
        )
        assert response.status_code == 200
        assert response.json()["is_user_set"] == 1
        assert "10:00" in response.json()["start_time"]

    def test_move_conflict_returns_409(self, client):
        seed_work_week(client)
        preferred = next_weekday()
        task_a = create_task(client, title="Task A", preferred_start=preferred, duration=60)
        task_b = create_task(client, title="Task B")
        slot_b_id = task_b["slot"]["id"]

        response = client.patch(
            f"/api/v1/schedule/slots/{slot_b_id}/move",
            json={"new_start_time": preferred},
        )
        assert response.status_code == 409

    def test_move_not_found(self, client):
        response = client.patch(
            "/api/v1/schedule/slots/9999/move",
            json={"new_start_time": next_weekday()},
        )
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Skip slot
# ---------------------------------------------------------------------------

class TestSkipSlot:
    def test_skip_slot(self, client):
        seed_work_week(client)
        task = create_task(client)
        slot_id = task["slot"]["id"]

        response = client.post(f"/api/v1/schedule/slots/{slot_id}/skip")
        assert response.status_code == 200
        assert response.json()["status"] == "skipped"

    def test_skip_not_found(self, client):
        response = client.post("/api/v1/schedule/slots/9999/skip")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Reschedule
# ---------------------------------------------------------------------------

class TestReschedule:
    def test_reschedule_returns_counts(self, client):
        seed_work_week(client)
        create_task(client)  # auto-assigned slot
        response = client.post("/api/v1/schedule/reschedule")
        assert response.status_code == 200
        data = response.json()
        assert "rescheduled_count" in data
        assert "unplaceable" in data

    def test_reschedule_with_from_date(self, client):
        seed_work_week(client)
        response = client.post(f"/api/v1/schedule/reschedule?from_date={future_date(1)}")
        assert response.status_code == 200

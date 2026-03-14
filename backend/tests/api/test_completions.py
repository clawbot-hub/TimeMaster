"""API tests for /api/v1/completions endpoints."""
from datetime import date, datetime, timedelta


def future_date(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def next_weekday(offset: int = 1) -> str:
    d = date.today() + timedelta(days=offset)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return datetime(d.year, d.month, d.day, 10, 0).isoformat() + "Z"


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


def force_slot_end_in_past(slot_id: int, db):
    """Move slot start/end to yesterday so it shows up as pending."""
    from app.models.schedule import ScheduledSlot
    slot = db.get(ScheduledSlot, slot_id)
    yesterday = date.today() - timedelta(days=1)
    slot.start_time = datetime(yesterday.year, yesterday.month, yesterday.day, 9, 0).isoformat()
    slot.end_time = datetime(yesterday.year, yesterday.month, yesterday.day, 9, 30).isoformat()
    db.commit()
    db.refresh(slot)


# ---------------------------------------------------------------------------
# GET /completions/pending
# ---------------------------------------------------------------------------

class TestPendingCompletions:
    def test_no_pending_when_empty(self, client):
        response = client.get("/api/v1/completions/pending")
        assert response.status_code == 200
        assert response.json() == []

    def test_pending_shows_past_unrecorded_slot(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        response = client.get("/api/v1/completions/pending")
        assert response.status_code == 200
        pending = response.json()
        assert len(pending) == 1
        assert pending[0]["slot_id"] == slot_id

    def test_pending_not_shown_after_completion_recorded(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        client.post("/api/v1/completions", json={"slot_id": slot_id, "status": "completed"})
        response = client.get("/api/v1/completions/pending")
        assert response.json() == []

    def test_future_slots_not_in_pending(self, client):
        seed_work_week(client)
        create_task(client, preferred_start=next_weekday())
        response = client.get("/api/v1/completions/pending")
        assert response.json() == []


# ---------------------------------------------------------------------------
# POST /completions
# ---------------------------------------------------------------------------

class TestCreateCompletion:
    def test_completed_status(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        response = client.post("/api/v1/completions", json={
            "slot_id": slot_id,
            "status": "completed",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "completed"
        assert data["rollover_slot_id"] is None

    def test_completed_marks_slot_completed(self, client, db):
        from app.models.schedule import ScheduledSlot
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        client.post("/api/v1/completions", json={"slot_id": slot_id, "status": "completed"})
        db.expire_all()
        slot = db.get(ScheduledSlot, slot_id)
        assert slot.status == "completed"

    def test_incomplete_triggers_rollover(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday(), duration=30)
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        response = client.post("/api/v1/completions", json={
            "slot_id": slot_id,
            "status": "incomplete",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["rollover_slot_id"] is not None

    def test_partial_rollover_uses_remaining_minutes(self, client, db):
        from app.models.schedule import ScheduledSlot
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday(), duration=60)
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        response = client.post("/api/v1/completions", json={
            "slot_id": slot_id,
            "status": "partial",
            "progress_pct": 50,
            "remaining_minutes": 30,
        })
        assert response.status_code == 201
        data = response.json()
        assert data["rollover_slot_id"] is not None

        # Verify the new slot is 30 min long
        db.expire_all()
        new_slot = db.get(ScheduledSlot, data["rollover_slot_id"])
        start = datetime.fromisoformat(new_slot.start_time)
        end = datetime.fromisoformat(new_slot.end_time)
        assert int((end - start).total_seconds() / 60) == 30

    def test_partial_requires_remaining_minutes(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        response = client.post("/api/v1/completions", json={
            "slot_id": slot_id,
            "status": "partial",
        })
        assert response.status_code == 422

    def test_duplicate_completion_returns_409(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        client.post("/api/v1/completions", json={"slot_id": slot_id, "status": "completed"})
        response = client.post("/api/v1/completions", json={"slot_id": slot_id, "status": "completed"})
        assert response.status_code == 409

    def test_not_found_slot(self, client):
        response = client.post("/api/v1/completions", json={
            "slot_id": 9999,
            "status": "completed",
        })
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# GET /completions
# ---------------------------------------------------------------------------

class TestListCompletions:
    def test_list_empty(self, client):
        response = client.get("/api/v1/completions")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_by_slot_id(self, client, db):
        seed_work_week(client)
        task = create_task(client, preferred_start=next_weekday())
        slot_id = task["slot"]["id"]
        force_slot_end_in_past(slot_id, db)

        client.post("/api/v1/completions", json={"slot_id": slot_id, "status": "completed"})
        response = client.get(f"/api/v1/completions?slot_id={slot_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["slot_id"] == slot_id

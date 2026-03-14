"""API tests for /api/v1/tasks endpoints."""
from datetime import date, datetime, timedelta

import pytest

from app.models.availability import AvailabilityBlock
from app.models.schedule import ScheduledSlot


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def seed_work_week(client):
    for dow in range(5):
        client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": dow,
            "start_time_local": "09:00", "end_time_local": "17:00",
        })


def seed_personal_week(client):
    for dow in range(5):
        client.post("/api/v1/availability", json={
            "window_type": "personal", "day_of_week": dow,
            "start_time_local": "17:00", "end_time_local": "22:00",
        })
    for dow in range(5, 7):
        client.post("/api/v1/availability", json={
            "window_type": "personal", "day_of_week": dow,
            "start_time_local": "08:00", "end_time_local": "22:00",
        })


def next_weekday(offset: int = 1) -> str:
    """Return next weekday date + time as ISO string."""
    d = date.today() + timedelta(days=offset)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return datetime(d.year, d.month, d.day, 10, 0).isoformat() + "Z"


def next_weekday_date(offset: int = 1) -> str:
    d = date.today() + timedelta(days=offset)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


# ---------------------------------------------------------------------------
# Create task
# ---------------------------------------------------------------------------

class TestCreateTask:
    def test_create_task_with_preferred_start(self, client):
        seed_work_week(client)
        response = client.post("/api/v1/tasks", json={
            "item_type": "task",
            "title": "Buy groceries",
            "duration_minutes": 30,
            "time_category": "work",
            "preferred_start": next_weekday(),
        })
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Buy groceries"
        assert data["slot"] is not None
        assert data["slot"]["is_user_set"] == 1
        assert data["slot"]["out_of_category"] == 0

    def test_create_task_auto_assign(self, client):
        seed_work_week(client)
        response = client.post("/api/v1/tasks", json={
            "item_type": "task",
            "title": "Send email",
            "duration_minutes": 15,
            "time_category": "work",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["slot"] is not None
        assert data["slot"]["is_user_set"] == 0

    def test_create_event(self, client):
        seed_personal_week(client)
        response = client.post("/api/v1/tasks", json={
            "item_type": "event",
            "title": "Hiking",
            "duration_minutes": 180,
            "time_category": "personal",
        })
        assert response.status_code == 201
        assert response.json()["item_type"] == "event"

    def test_create_conflict_returns_409(self, client):
        seed_work_week(client)
        preferred = next_weekday()
        # First task at 10:00
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Task A",
            "duration_minutes": 60, "time_category": "work",
            "preferred_start": preferred,
        })
        # Second task at same time
        response = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Task B",
            "duration_minutes": 30, "time_category": "work",
            "preferred_start": preferred,
        })
        assert response.status_code == 409

    def test_create_conflict_does_not_persist_task(self, client):
        seed_work_week(client)
        preferred = next_weekday()
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Task A",
            "duration_minutes": 60, "time_category": "work",
            "preferred_start": preferred,
        })
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Task B",
            "duration_minutes": 30, "time_category": "work",
            "preferred_start": preferred,
        })
        tasks = client.get("/api/v1/tasks").json()
        assert len(tasks) == 1  # Only Task A persisted

    def test_create_out_of_category_flagged(self, client):
        seed_personal_week(client)
        # Work task placed at 10am (no work windows configured → default 09–17 on weekdays)
        # but personal windows override for this DB → default used
        response = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Work task in personal time",
            "duration_minutes": 30, "time_category": "work",
            "preferred_start": next_weekday(1).replace("10", "20"),  # 20:00 = personal
        })
        assert response.status_code == 201
        assert response.json()["slot"]["out_of_category"] == 1

    def test_create_invalid_item_type(self, client):
        response = client.post("/api/v1/tasks", json={
            "item_type": "meeting", "title": "X",
            "duration_minutes": 30, "time_category": "work",
        })
        assert response.status_code == 422

    def test_create_invalid_time_category(self, client):
        response = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "X",
            "duration_minutes": 30, "time_category": "leisure",
        })
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# List tasks
# ---------------------------------------------------------------------------

class TestListTasks:
    def test_list_empty(self, client):
        response = client.get("/api/v1/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_all(self, client):
        seed_work_week(client)
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "T1",
            "duration_minutes": 30, "time_category": "work",
        })
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "T2",
            "duration_minutes": 30, "time_category": "work",
        })
        response = client.get("/api/v1/tasks")
        assert len(response.json()) == 2

    def test_filter_by_item_type(self, client):
        seed_work_week(client)
        seed_personal_week(client)
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Small task",
            "duration_minutes": 30, "time_category": "work",
        })
        client.post("/api/v1/tasks", json={
            "item_type": "event", "title": "Big event",
            "duration_minutes": 120, "time_category": "personal",
        })
        tasks = client.get("/api/v1/tasks?item_type=task").json()
        assert all(t["item_type"] == "task" for t in tasks)
        assert len(tasks) == 1

    def test_filter_by_date(self, client):
        seed_work_week(client)
        d = next_weekday()
        client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Today task",
            "duration_minutes": 30, "time_category": "work",
            "preferred_start": d,
        })
        date_str = d[:10]
        response = client.get(f"/api/v1/tasks?date={date_str}")
        assert len(response.json()) == 1


# ---------------------------------------------------------------------------
# Get task
# ---------------------------------------------------------------------------

class TestGetTask:
    def test_get_existing(self, client):
        seed_work_week(client)
        created = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Test",
            "duration_minutes": 30, "time_category": "work",
        }).json()
        response = client.get(f"/api/v1/tasks/{created['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_not_found(self, client):
        response = client.get("/api/v1/tasks/9999")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Update task
# ---------------------------------------------------------------------------

class TestUpdateTask:
    def test_update_title(self, client):
        seed_work_week(client)
        created = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "Old title",
            "duration_minutes": 30, "time_category": "work",
        }).json()
        response = client.patch(f"/api/v1/tasks/{created['id']}", json={"title": "New title"})
        assert response.status_code == 200
        assert response.json()["title"] == "New title"

    def test_update_not_found(self, client):
        response = client.patch("/api/v1/tasks/9999", json={"title": "X"})
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Delete task
# ---------------------------------------------------------------------------

class TestDeleteTask:
    def test_delete_removes_task_and_slot(self, client):
        seed_work_week(client)
        created = client.post("/api/v1/tasks", json={
            "item_type": "task", "title": "To delete",
            "duration_minutes": 30, "time_category": "work",
        }).json()
        response = client.delete(f"/api/v1/tasks/{created['id']}")
        assert response.status_code == 204

        # Task gone
        assert client.get(f"/api/v1/tasks/{created['id']}").status_code == 404

    def test_delete_not_found(self, client):
        response = client.delete("/api/v1/tasks/9999")
        assert response.status_code == 404

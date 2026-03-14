"""API tests for /api/v1/projects endpoints."""
from datetime import date, timedelta


def future_date(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def seed_work_week(client):
    for dow in range(5):
        client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": dow,
            "start_time_local": "09:00", "end_time_local": "17:00",
        })


def make_project(client, **kwargs):
    defaults = {
        "title": "Test Project",
        "total_hours": 4.0,
        "deadline": future_date(14),
        "daily_budget_minutes": 120,
        "time_category": "work",
    }
    defaults.update(kwargs)
    return client.post("/api/v1/projects", json=defaults)


# ---------------------------------------------------------------------------
# Create project
# ---------------------------------------------------------------------------

class TestCreateProject:
    def test_create_generates_blocks(self, client):
        seed_work_week(client)
        response = make_project(client, total_hours=4.0, daily_budget_minutes=120)
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Project"
        assert len(data["scheduled_blocks"]) > 0

    def test_blocks_are_auto_assigned(self, client):
        seed_work_week(client)
        data = make_project(client).json()
        for block in data["scheduled_blocks"]:
            assert block["is_user_set"] == 0
            assert block["is_locked"] == 0

    def test_total_block_time_matches_hours(self, client):
        seed_work_week(client)
        data = make_project(client, total_hours=2.0, daily_budget_minutes=120).json()
        total_min = sum(
            _duration(b["start_time"], b["end_time"])
            for b in data["scheduled_blocks"]
        )
        assert total_min == 2 * 60

    def test_at_risk_when_deadline_tight(self, client):
        seed_work_week(client)
        response = make_project(client, total_hours=40.0, deadline=future_date(1), daily_budget_minutes=60)
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "at_risk"

    def test_create_invalid_time_category(self, client):
        response = make_project(client, time_category="leisure")
        assert response.status_code == 422

    def test_create_invalid_total_hours(self, client):
        response = make_project(client, total_hours=0)
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# List projects
# ---------------------------------------------------------------------------

class TestListProjects:
    def test_list_empty(self, client):
        response = client.get("/api/v1/projects")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_filter_by_status(self, client):
        seed_work_week(client)
        make_project(client, title="Active")
        make_project(client, title="At Risk", total_hours=40.0, deadline=future_date(1))
        active = client.get("/api/v1/projects?status=active").json()
        at_risk = client.get("/api/v1/projects?status=at_risk").json()
        assert all(p["status"] == "active" for p in active)
        assert all(p["status"] == "at_risk" for p in at_risk)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class TestProjectDashboard:
    def test_dashboard_zero_progress(self, client):
        seed_work_week(client)
        project = make_project(client, total_hours=4.0).json()
        dashboard = client.get(f"/api/v1/projects/{project['id']}/dashboard").json()
        assert dashboard["progress_pct"] == 0.0
        assert dashboard["logged_minutes"] == 0
        assert dashboard["total_minutes"] == 4 * 60
        assert dashboard["remaining_minutes"] == 4 * 60

    def test_dashboard_with_progress(self, client, db):
        from app.models.project import Project
        seed_work_week(client)
        project = make_project(client, total_hours=4.0).json()

        # Manually update logged_minutes in DB
        p = db.get(Project, project["id"])
        p.logged_minutes = 120  # 2h done
        db.commit()

        dashboard = client.get(f"/api/v1/projects/{project['id']}/dashboard").json()
        assert dashboard["progress_pct"] == 50.0
        assert dashboard["remaining_minutes"] == 2 * 60

    def test_dashboard_on_track(self, client):
        seed_work_week(client)
        project = make_project(client, total_hours=2.0, deadline=future_date(14), daily_budget_minutes=120).json()
        dashboard = client.get(f"/api/v1/projects/{project['id']}/dashboard").json()
        assert dashboard["on_track"] is True

    def test_dashboard_not_found(self, client):
        response = client.get("/api/v1/projects/9999/dashboard")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Update project
# ---------------------------------------------------------------------------

class TestUpdateProject:
    def test_update_title(self, client):
        seed_work_week(client)
        project = make_project(client).json()
        response = client.patch(f"/api/v1/projects/{project['id']}", json={"title": "New Name"})
        assert response.status_code == 200
        assert response.json()["title"] == "New Name"

    def test_update_deadline_reschedules_blocks(self, client):
        seed_work_week(client)
        project = make_project(client, total_hours=2.0).json()
        old_block_count = len(project["scheduled_blocks"])

        # Extend deadline → should re-generate blocks
        new_deadline = future_date(28)
        response = client.patch(
            f"/api/v1/projects/{project['id']}", json={"deadline": new_deadline}
        )
        assert response.status_code == 200
        # Blocks should still be generated
        assert len(response.json()["scheduled_blocks"]) > 0

    def test_update_not_found(self, client):
        response = client.patch("/api/v1/projects/9999", json={"title": "X"})
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Delete project
# ---------------------------------------------------------------------------

class TestDeleteProject:
    def test_delete_removes_blocks(self, client, db):
        from app.models.schedule import ScheduledSlot
        seed_work_week(client)
        project = make_project(client).json()
        project_id = project["id"]

        response = client.delete(f"/api/v1/projects/{project_id}")
        assert response.status_code == 204

        # Project gone
        assert client.get(f"/api/v1/projects/{project_id}").status_code == 404

        # Blocks gone
        remaining = db.query(ScheduledSlot).filter(
            ScheduledSlot.slot_type == "project_block",
            ScheduledSlot.ref_id == project_id,
        ).all()
        assert remaining == []

    def test_delete_not_found(self, client):
        response = client.delete("/api/v1/projects/9999")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _duration(start: str, end: str) -> int:
    from datetime import datetime
    s = datetime.fromisoformat(start)
    e = datetime.fromisoformat(end)
    return int((e - s).total_seconds() / 60)

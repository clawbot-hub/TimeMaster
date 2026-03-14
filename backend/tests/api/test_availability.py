"""API tests for /api/v1/availability endpoints."""
import pytest


class TestAvailabilityList:
    def test_list_empty(self, client):
        response = client.get("/api/v1/availability")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_all(self, client):
        client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": 0,
            "start_time_local": "09:00", "end_time_local": "17:00",
        })
        client.post("/api/v1/availability", json={
            "window_type": "personal", "day_of_week": 5,
            "start_time_local": "08:00", "end_time_local": "22:00",
        })
        response = client.get("/api/v1/availability")
        assert response.status_code == 200
        assert len(response.json()) == 2

    def test_filter_by_window_type_work(self, client):
        client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": 0,
            "start_time_local": "09:00", "end_time_local": "17:00",
        })
        client.post("/api/v1/availability", json={
            "window_type": "personal", "day_of_week": 5,
            "start_time_local": "08:00", "end_time_local": "22:00",
        })
        response = client.get("/api/v1/availability?window_type=work")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["window_type"] == "work"

    def test_filter_by_window_type_personal(self, client):
        client.post("/api/v1/availability", json={
            "window_type": "personal", "day_of_week": 5,
            "start_time_local": "08:00", "end_time_local": "22:00",
        })
        response = client.get("/api/v1/availability?window_type=personal")
        assert response.status_code == 200
        assert response.json()[0]["window_type"] == "personal"

    def test_filter_invalid_window_type(self, client):
        response = client.get("/api/v1/availability?window_type=leisure")
        assert response.status_code == 400


class TestAvailabilityCreate:
    def test_create_work_window(self, client):
        response = client.post("/api/v1/availability", json={
            "window_type": "work",
            "day_of_week": 0,
            "start_time_local": "09:00",
            "end_time_local": "17:00",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["window_type"] == "work"
        assert data["day_of_week"] == 0
        assert data["is_active"] == 1

    def test_create_with_specific_date(self, client):
        response = client.post("/api/v1/availability", json={
            "window_type": "personal",
            "specific_date": "2026-03-20",
            "start_time_local": "10:00",
            "end_time_local": "18:00",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["specific_date"] == "2026-03-20"
        assert data["day_of_week"] is None

    def test_create_invalid_window_type(self, client):
        response = client.post("/api/v1/availability", json={
            "window_type": "leisure",
            "day_of_week": 0,
            "start_time_local": "09:00",
            "end_time_local": "17:00",
        })
        assert response.status_code == 422

    def test_create_invalid_day_of_week(self, client):
        response = client.post("/api/v1/availability", json={
            "window_type": "work",
            "day_of_week": 7,
            "start_time_local": "09:00",
            "end_time_local": "17:00",
        })
        assert response.status_code == 422


class TestAvailabilityUpdate:
    def test_update_times(self, client):
        created = client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": 1,
            "start_time_local": "09:00", "end_time_local": "17:00",
        }).json()

        response = client.put(f"/api/v1/availability/{created['id']}", json={
            "start_time_local": "08:00",
            "end_time_local": "18:00",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["start_time_local"] == "08:00"
        assert data["end_time_local"] == "18:00"

    def test_update_not_found(self, client):
        response = client.put("/api/v1/availability/9999", json={"start_time_local": "08:00"})
        assert response.status_code == 404

    def test_deactivate(self, client):
        created = client.post("/api/v1/availability", json={
            "window_type": "work", "day_of_week": 2,
            "start_time_local": "09:00", "end_time_local": "17:00",
        }).json()

        client.put(f"/api/v1/availability/{created['id']}", json={"is_active": 0})
        # Should not appear in list (filtered to is_active=1)
        response = client.get("/api/v1/availability")
        ids = [b["id"] for b in response.json()]
        assert created["id"] not in ids


class TestAvailabilityDelete:
    def test_delete(self, client):
        created = client.post("/api/v1/availability", json={
            "window_type": "personal", "day_of_week": 6,
            "start_time_local": "08:00", "end_time_local": "22:00",
        }).json()

        response = client.delete(f"/api/v1/availability/{created['id']}")
        assert response.status_code == 204

        response = client.get("/api/v1/availability")
        assert all(b["id"] != created["id"] for b in response.json())

    def test_delete_not_found(self, client):
        response = client.delete("/api/v1/availability/9999")
        assert response.status_code == 404


class TestAvailabilitySeedDefaults:
    def test_seed_creates_12_blocks(self, client):
        response = client.post("/api/v1/availability/seed-defaults")
        assert response.status_code == 201
        data = response.json()
        # 5 work (Mon-Fri) + 7 personal (5 evenings + Sat + Sun)
        assert len(data) == 12

    def test_seed_work_windows_are_9_to_5(self, client):
        client.post("/api/v1/availability/seed-defaults")
        work = client.get("/api/v1/availability?window_type=work").json()
        assert len(work) == 5
        for block in work:
            assert block["start_time_local"] == "09:00"
            assert block["end_time_local"] == "17:00"

    def test_seed_is_idempotent(self, client):
        client.post("/api/v1/availability/seed-defaults")
        client.post("/api/v1/availability/seed-defaults")
        response = client.get("/api/v1/availability")
        assert len(response.json()) == 12

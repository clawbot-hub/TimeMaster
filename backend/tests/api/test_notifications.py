"""API tests for /api/v1/notifications endpoints."""
from unittest.mock import patch


def make_subscription(client, endpoint="https://fcm.example.com/push/abc"):
    return client.post("/api/v1/notifications/subscribe", json={
        "endpoint": endpoint,
        "p256dh": "dGVzdC1rZXk=",
        "auth": "dGVzdC1hdXRo",
        "user_agent": "TestBrowser/1.0",
    })


# ---------------------------------------------------------------------------
# Subscribe / Unsubscribe
# ---------------------------------------------------------------------------

class TestSubscribe:
    def test_subscribe_creates_record(self, client):
        response = make_subscription(client)
        assert response.status_code == 201
        data = response.json()
        assert data["endpoint"] == "https://fcm.example.com/push/abc"
        assert data["is_active"] == 1

    def test_duplicate_endpoint_upserts(self, client):
        make_subscription(client)
        response = make_subscription(client)  # same endpoint
        assert response.status_code == 201
        assert response.json()["is_active"] == 1

    def test_resubscribe_reactivates_inactive(self, client):
        make_subscription(client)
        client.delete("/api/v1/notifications/subscribe?endpoint=https://fcm.example.com/push/abc")
        response = make_subscription(client)
        assert response.status_code == 201
        assert response.json()["is_active"] == 1

    def test_unsubscribe_sets_inactive(self, client):
        make_subscription(client)
        response = client.delete(
            "/api/v1/notifications/subscribe?endpoint=https://fcm.example.com/push/abc"
        )
        assert response.status_code == 204

    def test_unsubscribe_not_found(self, client):
        response = client.delete(
            "/api/v1/notifications/subscribe?endpoint=https://nonexistent.example.com"
        )
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# VAPID public key
# ---------------------------------------------------------------------------

class TestVapidKey:
    def test_returns_public_key(self, client):
        response = client.get("/api/v1/notifications/vapid-public-key")
        assert response.status_code == 200
        assert "public_key" in response.json()
        assert len(response.json()["public_key"]) > 0


# ---------------------------------------------------------------------------
# Test notification
# ---------------------------------------------------------------------------

class TestSendTest:
    def test_sends_to_active_subscriptions(self, client):
        make_subscription(client, endpoint="https://fcm.example.com/1")
        make_subscription(client, endpoint="https://fcm.example.com/2")

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            response = client.post("/api/v1/notifications/test", json={
                "title": "Test Title",
                "body": "Test Body",
            })

        assert response.status_code == 200
        assert response.json()["sent"] == 2

    def test_test_notification_default_payload(self, client):
        make_subscription(client)
        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            response = client.post("/api/v1/notifications/test", json={})
        assert response.status_code == 200

    def test_expired_subscription_marked_inactive(self, client, db):
        from pywebpush import WebPushException
        from app.models.notification import PushSubscription

        make_subscription(client)
        sub = db.query(PushSubscription).first()

        mock_response = __import__("unittest.mock", fromlist=["MagicMock"]).MagicMock()
        mock_response.status_code = 410
        exc = WebPushException("Gone")
        exc.response = mock_response

        with patch("app.services.push.send_push") as mock_send:
            mock_send.side_effect = exc
            response = client.post("/api/v1/notifications/test", json={})

        assert response.status_code == 200
        assert response.json()["sent"] == 0

        db.expire_all()
        refreshed = db.get(PushSubscription, sub.id)
        assert refreshed.is_active == 0


# ---------------------------------------------------------------------------
# Notification logs
# ---------------------------------------------------------------------------

class TestNotificationLogs:
    def test_logs_empty(self, client):
        response = client.get("/api/v1/notifications/logs")
        assert response.status_code == 200
        assert response.json() == []

    def test_logs_after_send(self, client):
        make_subscription(client)
        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            client.post("/api/v1/notifications/test", json={"title": "T", "body": "B"})

        response = client.get("/api/v1/notifications/logs")
        assert response.status_code == 200
        logs = response.json()
        assert len(logs) == 1
        assert logs[0]["notification_type"] == "test"
        assert logs[0]["status"] == "sent"

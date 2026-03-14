"""Unit tests for app/services/push.py."""
from unittest.mock import MagicMock, patch

import pytest

from app.models.notification import PushSubscription
from app.services import push as push_service


def _make_subscription(db, endpoint="https://fcm.example.com/push/abc") -> PushSubscription:
    sub = PushSubscription(
        endpoint=endpoint,
        p256dh="dGVzdC1rZXk=",
        auth="dGVzdC1hdXRo",
        user_agent="TestBrowser/1.0",
        is_active=1,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


class TestSendPush:
    def test_successful_send_returns_true(self):
        with patch("app.services.push.webpush") as mock_wp:
            mock_wp.return_value = None
            result = push_service.send_push(
                subscription_info={"endpoint": "https://example.com", "keys": {"p256dh": "x", "auth": "y"}},
                payload={"title": "Test"},
                vapid_private_key="fake-key",
                vapid_claims={"sub": "mailto:test@example.com"},
            )
        assert result is True

    def test_webpush_exception_is_re_raised(self):
        from pywebpush import WebPushException
        with patch("app.services.push.webpush") as mock_wp:
            mock_wp.side_effect = WebPushException("Failed")
            with pytest.raises(WebPushException):
                push_service.send_push(
                    subscription_info={"endpoint": "https://example.com", "keys": {"p256dh": "x", "auth": "y"}},
                    payload={"title": "Test"},
                    vapid_private_key="fake-key",
                    vapid_claims={"sub": "mailto:test@example.com"},
                )


class TestSendNotification:
    def test_successful_send_logs_sent(self, db):
        from app.models.notification import NotificationLog
        sub = _make_subscription(db)

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            result = push_service.send_notification(
                subscription_id=sub.id,
                slot_id=None,
                notification_type="reminder",
                payload={"title": "Reminder"},
                db=db,
            )

        assert result is True
        log = db.query(NotificationLog).filter(NotificationLog.subscription_id == sub.id).first()
        assert log is not None
        assert log.status == "sent"

    def test_410_response_marks_subscription_inactive(self, db):
        from pywebpush import WebPushException
        sub = _make_subscription(db)

        mock_response = MagicMock()
        mock_response.status_code = 410
        exc = WebPushException("Gone")
        exc.response = mock_response

        with patch("app.services.push.send_push") as mock_send:
            mock_send.side_effect = exc
            result = push_service.send_notification(
                subscription_id=sub.id,
                slot_id=None,
                notification_type="reminder",
                payload={"title": "Reminder"},
                db=db,
            )

        assert result is False
        db.expire_all()
        refreshed = db.get(PushSubscription, sub.id)
        assert refreshed.is_active == 0

        from app.models.notification import NotificationLog
        log = db.query(NotificationLog).filter(NotificationLog.subscription_id == sub.id).first()
        assert log.status == "expired"

    def test_non_410_error_logs_failed(self, db):
        from pywebpush import WebPushException
        sub = _make_subscription(db)

        mock_response = MagicMock()
        mock_response.status_code = 500
        exc = WebPushException("Internal Server Error")
        exc.response = mock_response

        with patch("app.services.push.send_push") as mock_send:
            mock_send.side_effect = exc
            result = push_service.send_notification(
                subscription_id=sub.id,
                slot_id=None,
                notification_type="reminder",
                payload={"title": "Reminder"},
                db=db,
            )

        assert result is False
        db.expire_all()
        sub_check = db.get(PushSubscription, sub.id)
        assert sub_check.is_active == 1  # Not deactivated for non-410

        from app.models.notification import NotificationLog
        log = db.query(NotificationLog).filter(NotificationLog.subscription_id == sub.id).first()
        assert log.status == "failed"

    def test_inactive_subscription_skipped(self, db):
        sub = _make_subscription(db)
        sub.is_active = 0
        db.commit()

        with patch("app.services.push.send_push") as mock_send:
            result = push_service.send_notification(
                subscription_id=sub.id,
                slot_id=None,
                notification_type="reminder",
                payload={"title": "Reminder"},
                db=db,
            )
        mock_send.assert_not_called()
        assert result is False

    def test_missing_subscription_returns_false(self, db):
        result = push_service.send_notification(
            subscription_id=9999,
            slot_id=None,
            notification_type="reminder",
            payload={"title": "Reminder"},
            db=db,
        )
        assert result is False


class TestBroadcastNotification:
    def test_sends_to_all_active_subscriptions(self, db):
        sub1 = _make_subscription(db, endpoint="https://fcm.example.com/1")
        sub2 = _make_subscription(db, endpoint="https://fcm.example.com/2")

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            sent = push_service.broadcast_notification(
                slot_id=None,
                notification_type="test",
                payload={"title": "Broadcast"},
                db=db,
            )

        assert sent == 2

    def test_skips_inactive_subscriptions(self, db):
        sub1 = _make_subscription(db, endpoint="https://fcm.example.com/1")
        sub2 = _make_subscription(db, endpoint="https://fcm.example.com/2")
        sub2.is_active = 0
        db.commit()

        with patch("app.services.push.send_push") as mock_send:
            mock_send.return_value = True
            sent = push_service.broadcast_notification(
                slot_id=None,
                notification_type="test",
                payload={"title": "Broadcast"},
                db=db,
            )

        assert sent == 1

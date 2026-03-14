"""
Web Push notification service using pywebpush.

Handles sending push notifications to registered subscriptions and
deactivating expired (410) subscriptions automatically.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from pywebpush import WebPushException, webpush

from app.config import settings

logger = logging.getLogger(__name__)


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def send_push(
    subscription_info: dict,
    payload: dict[str, Any],
    vapid_private_key: str,
    vapid_claims: dict,
) -> bool:
    """
    Send a Web Push notification.

    Returns True on success, False on failure.
    Raises webpush.WebPushException for non-410 errors so callers can inspect.
    """
    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=vapid_private_key,
            vapid_claims=vapid_claims,
        )
        return True
    except WebPushException as exc:
        raise


def send_notification(
    subscription_id: int,
    slot_id: int | None,
    notification_type: str,
    payload: dict[str, Any],
    db: Session,
) -> bool:
    """
    Send a push notification to a subscription and log the result.

    Returns True if sent successfully, False otherwise.
    Deactivates the subscription on 410 (subscription expired/unsubscribed).
    """
    from app.models.notification import NotificationLog, PushSubscription

    sub = db.get(PushSubscription, subscription_id)
    if not sub or not sub.is_active:
        return False

    subscription_info = {
        "endpoint": sub.endpoint,
        "keys": {
            "p256dh": sub.p256dh,
            "auth": sub.auth,
        },
    }

    vapid_claims = {
        "sub": f"mailto:{settings.ADMIN_EMAIL}",
    }

    status = "sent"
    try:
        send_push(
            subscription_info=subscription_info,
            payload=payload,
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims=vapid_claims,
        )
    except WebPushException as exc:
        status = "failed"
        response = getattr(exc, "response", None)
        if response is not None and response.status_code == 410:
            # Subscription has expired or been cancelled
            sub.is_active = 0
            db.commit()
            status = "expired"
        logger.warning("Push failed for subscription %d: %s", subscription_id, exc)
    except Exception as exc:
        status = "failed"
        logger.error("Unexpected push error for subscription %d: %s", subscription_id, exc)

    log = NotificationLog(
        subscription_id=subscription_id,
        slot_id=slot_id,
        notification_type=notification_type,
        payload=json.dumps(payload),
        sent_at=_now_utc(),
        status=status,
    )
    db.add(log)
    db.commit()

    return status == "sent"


def broadcast_notification(
    slot_id: int | None,
    notification_type: str,
    payload: dict[str, Any],
    db: Session,
) -> int:
    """
    Send a notification to all active push subscriptions.
    Returns the number of successful sends.
    """
    from app.models.notification import PushSubscription

    subs = db.query(PushSubscription).filter(PushSubscription.is_active == 1).all()
    sent = 0
    for sub in subs:
        if send_notification(sub.id, slot_id, notification_type, payload, db):
            sent += 1
    return sent

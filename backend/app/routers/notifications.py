from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models.notification import NotificationLog, PushSubscription
from app.schemas.notification import (
    NotificationLogResponse,
    SubscribeRequest,
    SubscribeResponse,
    TestNotificationRequest,
    VapidPublicKeyResponse,
)
from app.services.push import broadcast_notification

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.post("/subscribe", response_model=SubscribeResponse, status_code=201)
def subscribe(body: SubscribeRequest, db: Session = Depends(get_db)):
    """Register or re-activate a push subscription."""
    existing = (
        db.query(PushSubscription)
        .filter(PushSubscription.endpoint == body.endpoint)
        .first()
    )
    if existing:
        # Upsert: update keys and re-activate
        existing.p256dh = body.p256dh
        existing.auth = body.auth
        existing.user_agent = body.user_agent
        existing.is_active = 1
        db.commit()
        db.refresh(existing)
        return SubscribeResponse(id=existing.id, endpoint=existing.endpoint, is_active=existing.is_active)

    sub = PushSubscription(
        endpoint=body.endpoint,
        p256dh=body.p256dh,
        auth=body.auth,
        user_agent=body.user_agent,
        is_active=1,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return SubscribeResponse(id=sub.id, endpoint=sub.endpoint, is_active=sub.is_active)


@router.delete("/subscribe", status_code=204)
def unsubscribe(endpoint: str, db: Session = Depends(get_db)):
    """Deactivate a push subscription by endpoint."""
    sub = db.query(PushSubscription).filter(PushSubscription.endpoint == endpoint).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")
    sub.is_active = 0
    db.commit()


@router.get("/vapid-public-key", response_model=VapidPublicKeyResponse)
def get_vapid_public_key():
    """Return the VAPID public key for browser push subscription setup."""
    return VapidPublicKeyResponse(public_key=settings.VAPID_PUBLIC_KEY)


@router.post("/test", status_code=200)
def test_notification(body: TestNotificationRequest, db: Session = Depends(get_db)):
    """Send a test notification to all active subscriptions."""
    payload = {
        "title": body.title,
        "body": body.body,
        "tag": "test",
        "data": {"notification_type": "test"},
    }
    sent = broadcast_notification(
        slot_id=None,
        notification_type="test",
        payload=payload,
        db=db,
    )
    return {"sent": sent}


@router.get("/logs", response_model=list[NotificationLogResponse])
def get_logs(db: Session = Depends(get_db)):
    """Return all notification logs, newest first."""
    logs = db.query(NotificationLog).order_by(NotificationLog.sent_at.desc()).all()
    return [
        NotificationLogResponse(
            id=l.id,
            subscription_id=l.subscription_id,
            slot_id=l.slot_id,
            notification_type=l.notification_type,
            payload=l.payload,
            sent_at=l.sent_at,
            status=l.status,
        )
        for l in logs
    ]

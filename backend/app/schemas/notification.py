from typing import Optional

from pydantic import BaseModel


class SubscribeRequest(BaseModel):
    endpoint: str
    p256dh: str
    auth: str
    user_agent: Optional[str] = None


class SubscribeResponse(BaseModel):
    id: int
    endpoint: str
    is_active: int


class NotificationLogResponse(BaseModel):
    id: int
    subscription_id: int
    slot_id: Optional[int]
    notification_type: str
    payload: str
    sent_at: str
    status: str


class VapidPublicKeyResponse(BaseModel):
    public_key: str


class TestNotificationRequest(BaseModel):
    title: str = "TimeMaster Test"
    body: str = "This is a test notification"

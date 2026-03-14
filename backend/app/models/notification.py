from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"
    __table_args__ = (
        CheckConstraint("is_active IN (0, 1)", name="ck_push_sub_is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    p256dh: Mapped[str] = mapped_column(Text, nullable=False)
    auth: Mapped[str] = mapped_column(Text, nullable=False)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now)

    logs: Mapped[list["NotificationLog"]] = relationship(
        "NotificationLog", back_populates="subscription", cascade="all, delete-orphan"
    )


class NotificationLog(Base):
    __tablename__ = "notification_logs"
    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('reminder', 'end_prompt', 'rollover', 'test')",
            name="ck_notif_log_type",
        ),
        CheckConstraint(
            "status IN ('sent', 'failed', 'expired')",
            name="ck_notif_log_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subscription_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("push_subscriptions.id", ondelete="SET NULL"), nullable=True
    )
    slot_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("scheduled_slots.id", ondelete="CASCADE"), nullable=True
    )
    notification_type: Mapped[str] = mapped_column(String(15), nullable=False)
    payload: Mapped[str] = mapped_column(Text, nullable=False)  # JSON string
    sent_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="sent")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    subscription: Mapped["PushSubscription | None"] = relationship(
        "PushSubscription", back_populates="logs"
    )
    slot: Mapped["ScheduledSlot | None"] = relationship(  # noqa: F821
        "ScheduledSlot", back_populates="notification_logs"
    )

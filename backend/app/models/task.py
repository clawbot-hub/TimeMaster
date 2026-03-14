from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("item_type IN ('task', 'event')", name="ck_tasks_item_type"),
        CheckConstraint("time_category IN ('work', 'personal')", name="ck_tasks_time_category"),
        CheckConstraint("duration_minutes > 0", name="ck_tasks_duration_positive"),
        CheckConstraint("reminder_minutes >= 0", name="ck_tasks_reminder_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_type: Mapped[str] = mapped_column(String(10), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    time_category: Mapped[str] = mapped_column(String(10), nullable=False, default="personal")
    color_hex: Mapped[str] = mapped_column(String(7), nullable=False, default="#4A90E2")
    reminder_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    created_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now)
    updated_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now, onupdate=_now)

    # Slots are managed via the scheduler service; no ORM relationship needed here
    # (ScheduledSlot.ref_id is a plain integer FK shared by tasks and projects)

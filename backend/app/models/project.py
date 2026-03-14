from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'paused', 'completed', 'archived', 'at_risk')",
            name="ck_projects_status",
        ),
        CheckConstraint("time_category IN ('work', 'personal')", name="ck_projects_time_category"),
        CheckConstraint("total_hours > 0", name="ck_projects_total_hours_positive"),
        CheckConstraint("daily_budget_minutes > 0", name="ck_projects_budget_positive"),
        CheckConstraint("logged_minutes >= 0", name="ck_projects_logged_nonneg"),
        CheckConstraint("reminder_minutes >= 0", name="ck_projects_reminder_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_hours: Mapped[float] = mapped_column(Float, nullable=False)
    deadline: Mapped[str] = mapped_column(String(10), nullable=False)  # YYYY-MM-DD
    daily_budget_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    time_category: Mapped[str] = mapped_column(String(10), nullable=False, default="personal")
    color_hex: Mapped[str] = mapped_column(String(7), nullable=False, default="#7B68EE")
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="active")
    logged_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reminder_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    created_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now)
    updated_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now, onupdate=_now)

    # Blocks are managed via the scheduler service; no ORM relationship needed here
    # (ScheduledSlot.ref_id is a plain integer FK shared by tasks and projects)

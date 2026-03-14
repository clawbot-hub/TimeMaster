from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class CompletionRecord(Base):
    __tablename__ = "completion_records"
    __table_args__ = (
        CheckConstraint(
            "status IN ('completed', 'incomplete', 'partial')",
            name="ck_completions_status",
        ),
        
        CheckConstraint(
            "progress_pct IS NULL OR (progress_pct >= 0 AND progress_pct <= 100)",
            name="ck_completions_progress_range",
        ),
        CheckConstraint(
            "remaining_minutes IS NULL OR remaining_minutes >= 0",
            name="ck_completions_remaining_nonneg",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slot_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scheduled_slots.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    recorded_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now)
    status: Mapped[str] = mapped_column(String(15), nullable=False)
    progress_pct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    remaining_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    slot: Mapped["ScheduledSlot"] = relationship(  # noqa: F821
        "ScheduledSlot", back_populates="completion"
    )

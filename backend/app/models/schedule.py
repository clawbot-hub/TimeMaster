from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ScheduledSlot(Base):
    __tablename__ = "scheduled_slots"
    __table_args__ = (
        CheckConstraint(
            "slot_type IN ('task', 'event', 'project_block')",
            name="ck_slots_slot_type",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'completed', 'incomplete', 'skipped')",
            name="ck_slots_status",
        ),
        CheckConstraint("is_user_set IN (0, 1)", name="ck_slots_is_user_set"),
        CheckConstraint("is_locked IN (0, 1)", name="ck_slots_is_locked"),
        CheckConstraint("out_of_category IN (0, 1)", name="ck_slots_out_of_category"),
        Index("idx_slots_ref", "slot_type", "ref_id"),
        Index("idx_slots_time", "start_time", "end_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slot_type: Mapped[str] = mapped_column(String(15), nullable=False)
    ref_id: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[str] = mapped_column(String(50), nullable=False)
    end_time: Mapped[str] = mapped_column(String(50), nullable=False)
    is_user_set: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_locked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    out_of_category: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(15), nullable=False, default="scheduled")
    created_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now)
    updated_at: Mapped[str] = mapped_column(String(50), nullable=False, default=_now, onupdate=_now)

    completion: Mapped["CompletionRecord | None"] = relationship(  # noqa: F821
        "CompletionRecord",
        back_populates="slot",
        cascade="all, delete-orphan",
        uselist=False,
    )
    notification_logs: Mapped[list["NotificationLog"]] = relationship(  # noqa: F821
        "NotificationLog",
        back_populates="slot",
        cascade="all, delete-orphan",
    )

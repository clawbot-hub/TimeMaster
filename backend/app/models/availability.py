from typing import Optional

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AvailabilityBlock(Base):
    __tablename__ = "availability_blocks"
    __table_args__ = (
        CheckConstraint(
            "window_type IN ('work', 'personal')",
            name="ck_avail_window_type",
        ),
        CheckConstraint(
            "day_of_week IS NULL OR (day_of_week >= 0 AND day_of_week <= 6)",
            name="ck_avail_day_of_week",
        ),
        CheckConstraint("is_active IN (0, 1)", name="ck_avail_is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    window_type: Mapped[str] = mapped_column(String(10), nullable=False)
    # 0=Mon … 6=Sun; NULL when specific_date is set
    day_of_week: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    specific_date: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # YYYY-MM-DD
    start_time_local: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM
    end_time_local: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

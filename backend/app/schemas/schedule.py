from typing import Optional

from pydantic import BaseModel

from app.schemas.task import SlotDetail


class SlotWithMeta(BaseModel):
    slot_id: int
    slot_type: str
    ref_id: int
    title: str
    color_hex: str
    start_time: str
    end_time: str
    is_user_set: int
    is_locked: int
    out_of_category: int
    status: str


class DaySchedule(BaseModel):
    date: str
    slots: list[SlotWithMeta]


class WeekSchedule(BaseModel):
    week_start: str
    days: list[DaySchedule]


class LockResponse(BaseModel):
    slot_id: int
    is_locked: int


class MoveRequest(BaseModel):
    new_start_time: str  # ISO-8601 UTC


class RescheduleResult(BaseModel):
    rescheduled_count: int
    conflicts_resolved: int
    unplaceable: list[dict]

from typing import Optional

from pydantic import BaseModel, field_validator


class SlotDetail(BaseModel):
    id: int
    start_time: str
    end_time: str
    is_user_set: int
    is_locked: int
    out_of_category: int
    status: str

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    item_type: str
    title: str
    description: Optional[str] = None
    duration_minutes: int
    time_category: str = "personal"
    color_hex: str = "#4A90E2"
    reminder_minutes: int = 15
    preferred_start: Optional[str] = None  # ISO-8601 UTC; None = auto-assign

    @field_validator("item_type")
    @classmethod
    def validate_item_type(cls, v: str) -> str:
        if v not in ("task", "event"):
            raise ValueError("item_type must be 'task' or 'event'")
        return v

    @field_validator("time_category")
    @classmethod
    def validate_time_category(cls, v: str) -> str:
        if v not in ("work", "personal"):
            raise ValueError("time_category must be 'work' or 'personal'")
        return v

    @field_validator("duration_minutes")
    @classmethod
    def validate_duration(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("duration_minutes must be positive")
        return v


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    duration_minutes: Optional[int] = None
    time_category: Optional[str] = None
    color_hex: Optional[str] = None
    reminder_minutes: Optional[int] = None


class TaskResponse(BaseModel):
    id: int
    item_type: str
    title: str
    description: Optional[str]
    duration_minutes: int
    time_category: str
    color_hex: str
    reminder_minutes: int
    created_at: str
    updated_at: str
    slot: Optional[SlotDetail] = None

    model_config = {"from_attributes": True}

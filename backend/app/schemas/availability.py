from typing import Optional

from pydantic import BaseModel, field_validator


class AvailabilityBlockCreate(BaseModel):
    window_type: str
    day_of_week: Optional[int] = None
    specific_date: Optional[str] = None
    start_time_local: str
    end_time_local: str

    @field_validator("window_type")
    @classmethod
    def validate_window_type(cls, v: str) -> str:
        if v not in ("work", "personal"):
            raise ValueError("window_type must be 'work' or 'personal'")
        return v

    @field_validator("day_of_week")
    @classmethod
    def validate_day_of_week(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not (0 <= v <= 6):
            raise ValueError("day_of_week must be 0–6")
        return v


class AvailabilityBlockUpdate(BaseModel):
    window_type: Optional[str] = None
    day_of_week: Optional[int] = None
    specific_date: Optional[str] = None
    start_time_local: Optional[str] = None
    end_time_local: Optional[str] = None
    is_active: Optional[int] = None


class AvailabilityBlockResponse(BaseModel):
    id: int
    window_type: str
    day_of_week: Optional[int]
    specific_date: Optional[str]
    start_time_local: str
    end_time_local: str
    is_active: int

    model_config = {"from_attributes": True}

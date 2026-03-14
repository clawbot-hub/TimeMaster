from typing import Optional

from pydantic import BaseModel, field_validator

from app.schemas.task import SlotDetail


class ProjectCreate(BaseModel):
    title: str
    description: Optional[str] = None
    total_hours: float
    deadline: str  # YYYY-MM-DD
    daily_budget_minutes: int
    time_category: str = "work"
    color_hex: str = "#7B68EE"
    reminder_minutes: int = 15

    @field_validator("time_category")
    @classmethod
    def validate_time_category(cls, v: str) -> str:
        if v not in ("work", "personal"):
            raise ValueError("time_category must be 'work' or 'personal'")
        return v

    @field_validator("total_hours")
    @classmethod
    def validate_total_hours(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("total_hours must be positive")
        return v

    @field_validator("daily_budget_minutes")
    @classmethod
    def validate_daily_budget(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("daily_budget_minutes must be positive")
        return v


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    total_hours: Optional[float] = None
    deadline: Optional[str] = None
    daily_budget_minutes: Optional[int] = None
    time_category: Optional[str] = None
    color_hex: Optional[str] = None
    reminder_minutes: Optional[int] = None
    status: Optional[str] = None


class ProjectResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    total_hours: float
    deadline: str
    daily_budget_minutes: int
    time_category: str
    color_hex: str
    status: str
    logged_minutes: int
    reminder_minutes: int
    created_at: str
    updated_at: str
    scheduled_blocks: list[SlotDetail] = []

    model_config = {"from_attributes": True}


class ProjectDashboard(BaseModel):
    project_id: int
    title: str
    total_minutes: int
    logged_minutes: int
    remaining_minutes: int
    progress_pct: float
    deadline: str
    days_remaining: int
    daily_budget_minutes: int
    blocks_scheduled: int
    blocks_completed: int
    on_track: bool
    projected_completion: Optional[str]
    status: str

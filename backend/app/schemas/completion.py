from typing import Optional

from pydantic import BaseModel


class CompletionCreate(BaseModel):
    slot_id: int
    status: str  # completed | incomplete | partial
    progress_pct: Optional[int] = None
    remaining_minutes: Optional[int] = None
    notes: Optional[str] = None


class CompletionResponse(BaseModel):
    id: int
    slot_id: int
    recorded_at: str
    status: str
    progress_pct: Optional[int]
    remaining_minutes: Optional[int]
    notes: Optional[str]
    rollover_slot_id: Optional[int] = None  # new slot created by rollover (if any)


class PendingSlot(BaseModel):
    slot_id: int
    slot_type: str
    ref_id: int
    start_time: str
    end_time: str
    title: Optional[str] = None

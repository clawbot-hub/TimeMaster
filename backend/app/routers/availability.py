from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.availability import AvailabilityBlock
from app.schemas.availability import (
    AvailabilityBlockCreate,
    AvailabilityBlockResponse,
    AvailabilityBlockUpdate,
)

router = APIRouter(prefix="/api/v1/availability", tags=["availability"])

# Default windows seeded on first run
_DEFAULT_WORK_WINDOWS = [
    {"day_of_week": d, "start_time_local": "09:00", "end_time_local": "17:00"}
    for d in range(5)  # Mon–Fri
]
_DEFAULT_PERSONAL_WINDOWS = [
    # Weekday evenings
    *[
        {"day_of_week": d, "start_time_local": "17:00", "end_time_local": "22:00"}
        for d in range(5)
    ],
    # Weekend full day
    {"day_of_week": 5, "start_time_local": "08:00", "end_time_local": "22:00"},
    {"day_of_week": 6, "start_time_local": "08:00", "end_time_local": "22:00"},
]


@router.get("", response_model=list[AvailabilityBlockResponse])
def list_availability(
    window_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(AvailabilityBlock).filter(AvailabilityBlock.is_active == 1)
    if window_type:
        if window_type not in ("work", "personal"):
            raise HTTPException(status_code=400, detail="window_type must be 'work' or 'personal'")
        query = query.filter(AvailabilityBlock.window_type == window_type)
    return query.order_by(AvailabilityBlock.window_type, AvailabilityBlock.day_of_week).all()


@router.post("", response_model=AvailabilityBlockResponse, status_code=201)
def create_availability(body: AvailabilityBlockCreate, db: Session = Depends(get_db)):
    block = AvailabilityBlock(**body.model_dump())
    db.add(block)
    db.commit()
    db.refresh(block)
    return block


@router.put("/{block_id}", response_model=AvailabilityBlockResponse)
def update_availability(block_id: int, body: AvailabilityBlockUpdate, db: Session = Depends(get_db)):
    block = db.get(AvailabilityBlock, block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Availability block not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(block, field, value)
    db.commit()
    db.refresh(block)
    return block


@router.delete("/{block_id}", status_code=204)
def delete_availability(block_id: int, db: Session = Depends(get_db)):
    block = db.get(AvailabilityBlock, block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Availability block not found")
    db.delete(block)
    db.commit()


@router.post("/seed-defaults", response_model=list[AvailabilityBlockResponse], status_code=201)
def seed_defaults(db: Session = Depends(get_db)):
    """Seed default work/personal availability windows. Safe to call multiple times."""
    existing = db.query(AvailabilityBlock).count()
    if existing > 0:
        return db.query(AvailabilityBlock).all()

    blocks = []
    for w in _DEFAULT_WORK_WINDOWS:
        blocks.append(AvailabilityBlock(window_type="work", **w))
    for w in _DEFAULT_PERSONAL_WINDOWS:
        blocks.append(AvailabilityBlock(window_type="personal", **w))

    db.add_all(blocks)
    db.commit()
    for b in blocks:
        db.refresh(b)
    return blocks

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from db import get_session
from models import BookingCreate, EquipmentQualification, ScheduleEntry, User
from schedule_service import save_schedule_entry, validate_slot
from security import get_current_user


router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("", response_model=ScheduleEntry, status_code=201)
def create_booking(
    data: BookingCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),):

    starts_at = validate_slot(session, data.equipment_id, data.starts_at)

    qualification = session.get(
        EquipmentQualification,
        {"user_id": current_user.id, "equipment_id": data.equipment_id},
        with_for_update={"read": True},
    )

    if qualification is None:
        raise HTTPException(
            status_code=403,
            detail="Equipment qualification required",
        )

    booking = ScheduleEntry(
        equipment_id=data.equipment_id,
        starts_at=starts_at,
        user_id=current_user.id,
    )

    return save_schedule_entry(session, booking)


@router.post("/{booking_id}/cancel", response_model=ScheduleEntry)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),):

    booking = session.get(ScheduleEntry, booking_id, with_for_update=True)

    if booking is None or booking.kind not in ("booking", "maintenance"):
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.kind == "booking" and booking.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your booking")

    if booking.kind == "maintenance" and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


    if booking.cancelled_at is not None:
        return booking

    now = datetime.now(timezone.utc)
    if booking.starts_at <= now:
        raise HTTPException(status_code=409, detail="Booking has already started")

    booking.cancelled_at = now
    session.commit()
    session.refresh(booking)
    return booking



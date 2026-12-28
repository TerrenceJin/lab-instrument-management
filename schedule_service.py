from datetime import datetime, timezone

from fastapi import HTTPException
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from models import Equipment, ScheduleEntry


def validate_slot(session: Session, equipment_id: int, starts_at: datetime) -> datetime:
    start_utc = starts_at.astimezone(timezone.utc)

    if start_utc.minute or start_utc.second or start_utc.microsecond:
        raise HTTPException(status_code=422, detail="Choose an on-the-hour start time")
    if start_utc <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Choose a future start time")
    if session.get(Equipment, equipment_id) is None:
        raise HTTPException(status_code=404, detail="Equipment not found")

    return start_utc


def save_schedule_entry(session: Session, entry: ScheduleEntry) -> ScheduleEntry:
    session.add(entry)

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "uq_schedule_active_slot"
        ):
            raise HTTPException(
                status_code=409, detail="Equipment time slot is occupied"
            ) from exc
        raise

    session.refresh(entry)
    return entry
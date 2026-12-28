from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from db import get_session
from models import Equipment, EquipmentCreate

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import Query
from sqlmodel import col
from models import AvailabilitySlot, ScheduleEntry, MaintenanceCreate
from security import require_admin
from schedule_service import save_schedule_entry, validate_slot

router = APIRouter(prefix="/equipment", tags=["Equipment"])
LAB_TIMEZONE = ZoneInfo("America/New_York")


@router.post("",response_model=Equipment,status_code=201,dependencies=[Depends(require_admin)],)
def create_equipment(data: EquipmentCreate, session: Session = Depends(get_session)):
    equipment = Equipment.model_validate(data)
    session.add(equipment)
    session.commit()
    session.refresh(equipment)
    return equipment


@router.get("", response_model=list[Equipment])
def list_equipment(session: Session = Depends(get_session)):
    return session.exec(select(Equipment)).all()


@router.get("/{equipment_id}", response_model=Equipment)
def get_equipment(equipment_id: int, session: Session = Depends(get_session)):
    equipment = session.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return equipment



@router.get("/{equipment_id}/availability", response_model=list[AvailabilitySlot])
def get_availability(
    equipment_id: int,
    day: date = Query(alias="date", lt=date.max),
    session: Session = Depends(get_session),
):
    equipment = session.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=404, detail="Equipment not found")

    midnight = datetime.combine(day, time.min, LAB_TIMEZONE)
    start_utc = midnight.astimezone(timezone.utc)
    end_utc = (midnight + timedelta(days=1)).astimezone(timezone.utc)

    statement = select(ScheduleEntry.starts_at, ScheduleEntry.kind).where(
        ScheduleEntry.equipment_id == equipment_id,
        col(ScheduleEntry.cancelled_at).is_(None),
        ScheduleEntry.starts_at >= start_utc,
        ScheduleEntry.starts_at < end_utc,
    )

    kind_by_start = {
        start.astimezone(timezone.utc): kind
        for start, kind in session.exec(statement)
    }


    slots = []
    now_utc = datetime.now(timezone.utc)
    slot_utc = start_utc

    while slot_utc < end_utc:
        kind = kind_by_start.get(slot_utc)

        if kind == "maintenance":
            status = "maintenance"
        elif kind is not None:
            status = "occupied"
        elif slot_utc <= now_utc:
            status = "past"
        else:
            status = "available"

        slots.append(
            AvailabilitySlot(
                starts_at=slot_utc.astimezone(LAB_TIMEZONE),
                status=status,
            )
        )
        slot_utc += timedelta(hours=1)

    return slots



@router.post("/{equipment_id}/maintenance",response_model=ScheduleEntry,status_code=201,
                    dependencies=[Depends(require_admin)],)
def create_maintenance(
    equipment_id: int,
    data: MaintenanceCreate,
    session: Session = Depends(get_session),):
    starts_at = validate_slot(session, equipment_id, data.starts_at)

    entry = ScheduleEntry(
        equipment_id=equipment_id,
        starts_at=starts_at,
        kind="maintenance",
    )
    return save_schedule_entry(session, entry)
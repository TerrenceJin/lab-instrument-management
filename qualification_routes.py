from fastapi import APIRouter, Depends, HTTPException, Response
from psycopg.errors import ForeignKeyViolation
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from db import get_session
from models import EquipmentQualification
from security import require_admin


router = APIRouter(
    prefix="/equipment/{equipment_id}/qualifications",
    tags=["Qualifications"],
    dependencies=[Depends(require_admin)],
)


@router.put(
    "/{user_id}",
    status_code=201,
    response_class=Response,
    responses={204: {"description": "Qualification already exists"}},
)
def grant_qualification(
    equipment_id: int,
    user_id: int,
    session: Session = Depends(get_session),
) -> Response:
    statement = (
        insert(EquipmentQualification)
        .values(user_id=user_id, equipment_id=equipment_id)
        .on_conflict_do_nothing(index_elements=["user_id", "equipment_id"])
        .returning(EquipmentQualification.user_id)
    )

    try:
        inserted_user_id = session.exec(statement).scalar_one_or_none()
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if isinstance(exc.orig, ForeignKeyViolation):
            raise HTTPException(
                status_code=404,
                detail="User or equipment not found",
            ) from exc
        raise

    if inserted_user_id is None:
        return Response(status_code=204)
    return Response(status_code=201)


@router.delete("/{user_id}", status_code=204, response_class=Response)
def revoke_qualification(
    equipment_id: int,
    user_id: int,
    session: Session = Depends(get_session),
) -> Response:
    statement = delete(EquipmentQualification).where(
        EquipmentQualification.user_id == user_id,
        EquipmentQualification.equipment_id == equipment_id,
    )
    session.exec(statement)
    session.commit()
    return Response(status_code=204)
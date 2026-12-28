from sqlalchemy import String, DateTime, Index, text
from datetime import datetime
from pydantic import AwareDatetime
from sqlmodel import Field, SQLModel
from typing import Literal
from pydantic import SecretStr
from sqlalchemy import Text, UniqueConstraint, CheckConstraint

class EquipmentCreate(SQLModel):
    name: str = Field(min_length=1, max_length=120, sa_type=String(120))
    location: str = Field(min_length=1, max_length=120, sa_type=String(120))


class Equipment(EquipmentCreate, table=True):
    id: int | None = Field(default=None, primary_key=True)



class BookingCreate(SQLModel):
    equipment_id: int = Field(gt=0)
    starts_at: AwareDatetime


class ScheduleEntry(SQLModel, table=True):
    __tablename__ = "schedule_entries"
    __table_args__ = (
        Index(
            "uq_schedule_active_slot",
            "equipment_id",
            "starts_at",
            unique=True,
            postgresql_where=text("cancelled_at IS NULL"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    equipment_id: int = Field(foreign_key="equipment.id")
    user_id: int | None = Field(default=None, foreign_key="users.id")
    starts_at: datetime = Field(sa_type=DateTime(timezone=True))
    kind: str = Field(default="booking", sa_type=String(20))
    cancelled_at: datetime | None = Field(
        default=None, sa_type=DateTime(timezone=True)
    )


class MaintenanceCreate(SQLModel):
    starts_at: AwareDatetime


class AvailabilitySlot(SQLModel):
    starts_at: AwareDatetime
    status: Literal["available", "occupied", "maintenance", "past"]


class UserCreate(SQLModel):
    username: str = Field(min_length=1, max_length=50)
    password: SecretStr


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("username", name="uq_users_username"),
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(sa_type=String(50))
    password_hash: str = Field(sa_type=Text())
    role: str = Field(
        default="user",
        sa_type=String(10),
        nullable=False,
        sa_column_kwargs={"server_default": "user"},
    )


class UserPublic(SQLModel):
    id: int
    username: str
    role: Literal["user", "admin"]



class LoginRequest(SQLModel):
    username: str = Field(min_length=1, max_length=50)
    password: SecretStr


class TokenResponse(SQLModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"



class EquipmentQualification(SQLModel, table=True):
    __tablename__ = "equipment_qualifications"

    user_id: int = Field(foreign_key="users.id", primary_key=True)
    equipment_id: int = Field(foreign_key="equipment.id", primary_key=True)
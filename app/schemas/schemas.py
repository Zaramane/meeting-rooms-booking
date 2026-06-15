from __future__ import annotations

from datetime import date, time

from pydantic import BaseModel, ConfigDict, Field

from app.models.models import Role


# ---------- Auth ----------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=4, max_length=128)
    role: Role = Role.EMPLOYEE


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: Role


# ---------- Rooms / Slots ----------
class SlotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_time: time
    end_time: time


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    capacity: int = Field(default=0, ge=0)


class RoomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    slots: list[SlotRead] = []


class SlotCreate(BaseModel):
    start_time: time
    end_time: time


# ---------- Availability ----------
class SlotAvailability(BaseModel):
    slot_id: int
    start_time: time
    end_time: time
    is_available: bool


class RoomAvailability(BaseModel):
    room_id: int
    room_name: str
    slots: list[SlotAvailability]


# ---------- Bookings ----------
class BookingCreate(BaseModel):
    slot_id: int
    booking_date: date


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slot_id: int
    user_id: int
    booking_date: date

from __future__ import annotations

import enum
from datetime import date, time

from sqlalchemy import (
    Date,
    Enum,
    ForeignKey,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Role(str, enum.Enum):
    EMPLOYEE = "employee"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(
        Enum(Role, name="user_role"), default=Role.EMPLOYEE
    )

    bookings: Mapped[list[Booking]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    capacity: Mapped[int] = mapped_column(default=0)

    slots: Mapped[list[Slot]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )


class Slot(Base):
    """Заранее заданный временной слот комнаты, например 09:00-11:00."""

    __tablename__ = "slots"
    __table_args__ = (
        UniqueConstraint("room_id", "start_time", "end_time", name="uq_slot"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(
        ForeignKey("rooms.id", ondelete="CASCADE")
    )
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)

    room: Mapped[Room] = relationship(back_populates="slots")
    bookings: Mapped[list[Booking]] = relationship(
        back_populates="slot", cascade="all, delete-orphan"
    )


class Booking(Base):
    """Бронирование конкретного слота на конкретную дату.

    Уникальность (slot_id, booking_date) гарантирует отсутствие наложений:
    один слот в один день может быть забронирован только один раз.
    """

    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint("slot_id", "booking_date", name="uq_slot_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slot_id: Mapped[int] = mapped_column(
        ForeignKey("slots.id", ondelete="CASCADE")
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    booking_date: Mapped[date] = mapped_column(Date, index=True)

    slot: Mapped[Slot] = relationship(back_populates="bookings")
    user: Mapped[User] = relationship(back_populates="bookings")

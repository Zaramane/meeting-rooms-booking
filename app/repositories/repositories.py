from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import Booking, Room, Slot, User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_username(self, username: str) -> User | None:
        res = await self.session.execute(
            select(User).where(User.username == username)
        )
        return res.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def create(self, user: User) -> User:
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user


class RoomRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_all(self) -> list[Room]:
        res = await self.session.execute(
            select(Room).options(selectinload(Room.slots)).order_by(Room.id)
        )
        return list(res.scalars().all())

    async def get(self, room_id: int) -> Room | None:
        res = await self.session.execute(
            select(Room)
            .options(selectinload(Room.slots))
            .where(Room.id == room_id)
        )
        return res.scalar_one_or_none()

    async def create(self, room: Room) -> Room:
        self.session.add(room)
        await self.session.commit()
        await self.session.refresh(room, attribute_names=["slots"])
        return room


class SlotRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, slot_id: int) -> Slot | None:
        return await self.session.get(Slot, slot_id)

    async def create(self, slot: Slot) -> Slot:
        self.session.add(slot)
        await self.session.commit()
        await self.session.refresh(slot)
        return slot


class BookingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, booking_id: int) -> Booking | None:
        return await self.session.get(Booking, booking_id)

    async def get_by_slot_and_date(
        self, slot_id: int, booking_date: date
    ) -> Booking | None:
        res = await self.session.execute(
            select(Booking).where(
                Booking.slot_id == slot_id,
                Booking.booking_date == booking_date,
            )
        )
        return res.scalar_one_or_none()

    async def booked_slot_ids_on_date(self, booking_date: date) -> set[int]:
        res = await self.session.execute(
            select(Booking.slot_id).where(Booking.booking_date == booking_date)
        )
        return set(res.scalars().all())

    async def list_for_user(self, user_id: int) -> list[Booking]:
        res = await self.session.execute(
            select(Booking)
            .where(Booking.user_id == user_id)
            .order_by(Booking.booking_date)
        )
        return list(res.scalars().all())

    async def create(self, booking: Booking) -> Booking:
        self.session.add(booking)
        await self.session.commit()
        await self.session.refresh(booking)
        return booking

    async def delete(self, booking: Booking) -> None:
        await self.session.delete(booking)
        await self.session.commit()

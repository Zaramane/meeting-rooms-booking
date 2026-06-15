from __future__ import annotations

from datetime import date

from app.models.models import Room, Slot
from app.repositories.repositories import (
    BookingRepository,
    RoomRepository,
    SlotRepository,
)
from app.schemas.schemas import (
    RoomAvailability,
    SlotAvailability,
)


class RoomError(Exception):
    """Ошибка операции с комнатами/слотами."""


class RoomService:
    def __init__(
        self,
        rooms: RoomRepository,
        slots: SlotRepository,
        bookings: BookingRepository,
    ) -> None:
        self.rooms = rooms
        self.slots = slots
        self.bookings = bookings

    async def list_rooms(self) -> list[Room]:
        return await self.rooms.list_all()

    async def create_room(self, name: str, capacity: int) -> Room:
        return await self.rooms.create(Room(name=name, capacity=capacity))

    async def add_slot(
        self, room_id: int, start, end
    ) -> Slot:
        room = await self.rooms.get(room_id)
        if room is None:
            raise RoomError("Комната не найдена")
        if start >= end:
            raise RoomError("Время начала должно быть раньше времени окончания")
        return await self.slots.create(
            Slot(room_id=room_id, start_time=start, end_time=end)
        )

    async def availability(self, on_date: date) -> list[RoomAvailability]:
        """Доступность всех комнат на конкретную дату."""
        rooms = await self.rooms.list_all()
        booked = await self.bookings.booked_slot_ids_on_date(on_date)
        result: list[RoomAvailability] = []
        for room in rooms:
            slots = [
                SlotAvailability(
                    slot_id=s.id,
                    start_time=s.start_time,
                    end_time=s.end_time,
                    is_available=s.id not in booked,
                )
                for s in sorted(room.slots, key=lambda x: x.start_time)
            ]
            result.append(
                RoomAvailability(
                    room_id=room.id, room_name=room.name, slots=slots
                )
            )
        return result

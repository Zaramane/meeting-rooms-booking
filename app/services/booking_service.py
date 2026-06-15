from __future__ import annotations

from datetime import date

from sqlalchemy.exc import IntegrityError

from app.models.models import Booking, Role, User
from app.repositories.repositories import BookingRepository, SlotRepository


class BookingError(Exception):
    """Бизнес-ошибка бронирования (конфликт, нет слота и т.п.)."""


class AccessDeniedError(Exception):
    """Нарушение прав доступа."""


class BookingService:
    def __init__(
        self, bookings: BookingRepository, slots: SlotRepository
    ) -> None:
        self.bookings = bookings
        self.slots = slots

    async def create_booking(
        self, user: User, slot_id: int, booking_date: date
    ) -> Booking:
        slot = await self.slots.get(slot_id)
        if slot is None:
            raise BookingError("Слот не найден")

        existing = await self.bookings.get_by_slot_and_date(
            slot_id, booking_date
        )
        if existing is not None:
            raise BookingError("Слот уже забронирован на эту дату")

        booking = Booking(
            slot_id=slot_id, user_id=user.id, booking_date=booking_date
        )
        try:
            return await self.bookings.create(booking)
        except IntegrityError:
            # Защита от гонки: уникальный индекс (slot_id, booking_date)
            raise BookingError("Слот уже забронирован на эту дату")

    async def list_my_bookings(self, user: User) -> list[Booking]:
        return await self.bookings.list_for_user(user.id)

    async def cancel_booking(self, user: User, booking_id: int) -> None:
        booking = await self.bookings.get(booking_id)
        if booking is None:
            raise BookingError("Бронирование не найдено")

        # Сотрудник может отменять только свои; админ — любые.
        if user.role != Role.ADMIN and booking.user_id != user.id:
            raise AccessDeniedError(
                "Нельзя отменять чужие бронирования"
            )
        await self.bookings.delete(booking)

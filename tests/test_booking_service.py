from __future__ import annotations

from datetime import date

import pytest

from app.models.models import Role
from app.repositories.repositories import (
    BookingRepository,
    SlotRepository,
)
from app.services.booking_service import (
    BookingError,
    BookingService,
    AccessDeniedError,
)

D = date(2026, 6, 15)


@pytest.mark.asyncio
async def test_create_booking_ok(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        b = await svc.create_booking(seeded["emp1"], seeded["slots"][0], D)
        assert b.id is not None
        assert b.user_id == seeded["emp1"].id


@pytest.mark.asyncio
async def test_double_booking_conflict(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        await svc.create_booking(seeded["emp1"], seeded["slots"][0], D)
        with pytest.raises(BookingError):
            await svc.create_booking(seeded["emp2"], seeded["slots"][0], D)


@pytest.mark.asyncio
async def test_same_slot_other_date_ok(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        await svc.create_booking(seeded["emp1"], seeded["slots"][0], D)
        b2 = await svc.create_booking(
            seeded["emp2"], seeded["slots"][0], date(2026, 6, 16)
        )
        assert b2.id is not None


@pytest.mark.asyncio
async def test_employee_cannot_cancel_others(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        b = await svc.create_booking(seeded["emp1"], seeded["slots"][0], D)
        with pytest.raises(AccessDeniedError):
            await svc.cancel_booking(seeded["emp2"], b.id)


@pytest.mark.asyncio
async def test_admin_can_cancel_any(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        b = await svc.create_booking(seeded["emp1"], seeded["slots"][0], D)
        await svc.cancel_booking(seeded["admin"], b.id)
        assert await BookingRepository(s).get(b.id) is None


@pytest.mark.asyncio
async def test_cancel_unknown_booking(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        with pytest.raises(BookingError):
            await svc.cancel_booking(seeded["emp1"], 99999)


@pytest.mark.asyncio
async def test_booking_unknown_slot(session_factory, seeded):
    async with session_factory() as s:
        svc = BookingService(BookingRepository(s), SlotRepository(s))
        with pytest.raises(BookingError):
            await svc.create_booking(seeded["emp1"], 99999, D)

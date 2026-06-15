from __future__ import annotations

from datetime import time

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal, Base, engine
from app.models.models import Role, Room, Slot, User


async def create_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_demo_data() -> None:
    """Создаёт пару пользователей и комнаты со слотами, если БД пуста."""
    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(User).limit(1))
        if existing.scalar_one_or_none() is not None:
            return

        admin = User(
            username="admin",
            hashed_password=hash_password("admin"),
            role=Role.ADMIN,
        )
        employee = User(
            username="employee",
            hashed_password=hash_password("employee"),
            role=Role.EMPLOYEE,
        )
        session.add_all([admin, employee])

        room_a = Room(name="Переговорная A", capacity=6)
        room_b = Room(name="Переговорная B", capacity=12)
        room_a.slots = [
            Slot(start_time=time(9, 0), end_time=time(11, 0)),
            Slot(start_time=time(11, 0), end_time=time(13, 0)),
            Slot(start_time=time(13, 0), end_time=time(16, 0)),
        ]
        room_b.slots = [
            Slot(start_time=time(10, 0), end_time=time(12, 0)),
            Slot(start_time=time(14, 0), end_time=time(18, 0)),
        ]
        session.add_all([room_a, room_b])
        await session.commit()

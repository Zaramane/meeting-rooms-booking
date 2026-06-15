from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import time

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.api.deps import get_current_user
from app.db.session import Base, get_session
from app.main import app
from app.models.models import Role, Room, Slot, User
from app.core.security import hash_password

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(TEST_DB_URL, future=True)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    return async_sessionmaker(bind=engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def seeded(session_factory) -> dict:
    """Наполняет тестовую БД пользователями, комнатой и слотами."""
    async with session_factory() as session:
        admin = User(
            username="admin",
            hashed_password=hash_password("admin"),
            role=Role.ADMIN,
        )
        emp1 = User(
            username="emp1",
            hashed_password=hash_password("pass1"),
            role=Role.EMPLOYEE,
        )
        emp2 = User(
            username="emp2",
            hashed_password=hash_password("pass2"),
            role=Role.EMPLOYEE,
        )
        session.add_all([admin, emp1, emp2])

        room = Room(name="Room 1", capacity=4)
        room.slots = [
            Slot(start_time=time(9, 0), end_time=time(11, 0)),
            Slot(start_time=time(13, 0), end_time=time(16, 0)),
        ]
        session.add(room)
        await session.commit()
        await session.refresh(admin)
        await session.refresh(emp1)
        await session.refresh(emp2)
        await session.refresh(room, attribute_names=["slots"])
        return {
            "admin": admin,
            "emp1": emp1,
            "emp2": emp2,
            "room": room,
            "slots": [s.id for s in room.slots],
        }


@pytest_asyncio.fixture
async def client(
    session_factory, seeded
) -> AsyncGenerator[AsyncClient, None]:
    """HTTP-клиент с переопределённой сессией БД (без аутентификации)."""

    async def override_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_session] = override_session
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()

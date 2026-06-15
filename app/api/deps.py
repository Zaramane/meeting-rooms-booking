from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_session
from app.models.models import Role, User
from app.repositories.repositories import (
    BookingRepository,
    RoomRepository,
    SlotRepository,
    UserRepository,
)
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.room_service import RoomService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------- Репозитории ----------
def get_user_repo(
    session: AsyncSession = Depends(get_session),
) -> UserRepository:
    return UserRepository(session)


def get_room_repo(
    session: AsyncSession = Depends(get_session),
) -> RoomRepository:
    return RoomRepository(session)


def get_slot_repo(
    session: AsyncSession = Depends(get_session),
) -> SlotRepository:
    return SlotRepository(session)


def get_booking_repo(
    session: AsyncSession = Depends(get_session),
) -> BookingRepository:
    return BookingRepository(session)


# ---------- Сервисы ----------
def get_auth_service(
    users: UserRepository = Depends(get_user_repo),
) -> AuthService:
    return AuthService(users)


def get_room_service(
    rooms: RoomRepository = Depends(get_room_repo),
    slots: SlotRepository = Depends(get_slot_repo),
    bookings: BookingRepository = Depends(get_booking_repo),
) -> RoomService:
    return RoomService(rooms, slots, bookings)


def get_booking_service(
    bookings: BookingRepository = Depends(get_booking_repo),
    slots: SlotRepository = Depends(get_slot_repo),
) -> BookingService:
    return BookingService(bookings, slots)


# ---------- Аутентификация ----------
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    users: UserRepository = Depends(get_user_repo),
) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Недействительные учётные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        raise credentials_exc
    user = await users.get_by_username(payload["sub"])
    if user is None:
        raise credentials_exc
    return user


async def require_admin(
    user: User = Depends(get_current_user),
) -> User:
    if user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Требуются права администратора",
        )
    return user

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_booking_service, get_current_user
from app.models.models import User
from app.schemas.schemas import BookingCreate, BookingRead
from app.services.booking_service import (
    BookingError,
    BookingService,
    AccessDeniedError,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("", response_model=list[BookingRead])
async def my_bookings(
    user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
):
    """Список собственных бронирований текущего пользователя."""
    return await service.list_my_bookings(user)


@router.post(
    "", response_model=BookingRead, status_code=status.HTTP_201_CREATED
)
async def create_booking(
    data: BookingCreate,
    user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
):
    try:
        return await service.create_booking(
            user, data.slot_id, data.booking_date
        )
    except BookingError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
):
    """Отмена брони. Сотрудник — только свои, админ — любые."""
    try:
        await service.cancel_booking(user, booking_id)
    except AccessDeniedError as e:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(e))
    except BookingError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))

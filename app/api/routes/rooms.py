from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import (
    get_current_user,
    get_room_service,
    require_admin,
)
from app.models.models import User
from app.schemas.schemas import (
    RoomAvailability,
    RoomCreate,
    RoomRead,
    SlotCreate,
    SlotRead,
)
from app.services.room_service import RoomError, RoomService

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.get("", response_model=list[RoomRead])
async def list_rooms(
    _: User = Depends(get_current_user),
    service: RoomService = Depends(get_room_service),
):
    return await service.list_rooms()


@router.post(
    "", response_model=RoomRead, status_code=status.HTTP_201_CREATED
)
async def create_room(
    data: RoomCreate,
    _: User = Depends(require_admin),
    service: RoomService = Depends(get_room_service),
):
    return await service.create_room(data.name, data.capacity)


@router.post(
    "/{room_id}/slots",
    response_model=SlotRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_slot(
    room_id: int,
    data: SlotCreate,
    _: User = Depends(require_admin),
    service: RoomService = Depends(get_room_service),
):
    try:
        return await service.add_slot(room_id, data.start_time, data.end_time)
    except RoomError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))


@router.get("/availability", response_model=list[RoomAvailability])
async def availability(
    on_date: date = Query(..., alias="date", description="Дата YYYY-MM-DD"),
    _: User = Depends(get_current_user),
    service: RoomService = Depends(get_room_service),
):
    """Доступность всех комнат и их слотов на конкретную дату."""
    return await service.availability(on_date)

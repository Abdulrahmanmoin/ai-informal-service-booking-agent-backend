from fastapi import APIRouter, Depends, HTTPException, Query, status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.bookings import crud
from app.modules.bookings.models import BookingStatus
from app.modules.bookings.schemas import BookingCreate, BookingRead, BookingUpdate

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingRead, status_code=http_status.HTTP_201_CREATED)
async def create_booking(
    payload: BookingCreate,
    session: AsyncSession = Depends(get_session),
) -> BookingRead:
    return await crud.create_booking(session, payload)


@router.get("", response_model=list[BookingRead])
async def list_bookings(
    skip: int = 0,
    limit: int = Query(50, le=200),
    status: BookingStatus | None = None,
    provider_id: int | None = None,
    service_request_id: int | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[BookingRead]:
    return await crud.list_bookings(
        session,
        skip=skip,
        limit=limit,
        status=status,
        provider_id=provider_id,
        service_request_id=service_request_id,
    )


@router.get("/{booking_id}", response_model=BookingRead)
async def get_booking(
    booking_id: int,
    session: AsyncSession = Depends(get_session),
) -> BookingRead:
    booking = await crud.get_booking(session, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking


@router.patch("/{booking_id}", response_model=BookingRead)
async def update_booking(
    booking_id: int,
    payload: BookingUpdate,
    session: AsyncSession = Depends(get_session),
) -> BookingRead:
    booking = await crud.get_booking(session, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return await crud.update_booking(session, booking, payload)


@router.delete("/{booking_id}", status_code=http_status.HTTP_204_NO_CONTENT)
async def delete_booking(
    booking_id: int,
    session: AsyncSession = Depends(get_session),
) -> None:
    booking = await crud.get_booking(session, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    await crud.delete_booking(session, booking)

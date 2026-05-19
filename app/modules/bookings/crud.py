from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bookings.models import Booking, BookingStatus
from app.modules.bookings.schemas import BookingCreate, BookingUpdate


async def create_booking(session: AsyncSession, data: BookingCreate) -> Booking:
    booking = Booking.model_validate(data)
    session.add(booking)
    await session.commit()
    await session.refresh(booking)
    return booking


async def get_booking(session: AsyncSession, booking_id: int) -> Booking | None:
    return await session.get(Booking, booking_id)


async def list_bookings(
    session: AsyncSession,
    *,
    skip: int = 0,
    limit: int = 50,
    status: BookingStatus | None = None,
    provider_id: int | None = None,
    service_request_id: int | None = None,
) -> list[Booking]:
    stmt = select(Booking)
    if status is not None:
        stmt = stmt.where(Booking.status == status)
    if provider_id is not None:
        stmt = stmt.where(Booking.provider_id == provider_id)
    if service_request_id is not None:
        stmt = stmt.where(Booking.service_request_id == service_request_id)
    stmt = stmt.order_by(Booking.id).offset(skip).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update_booking(
    session: AsyncSession, booking: Booking, data: BookingUpdate
) -> Booking:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(booking, key, value)
    session.add(booking)
    await session.commit()
    await session.refresh(booking)
    return booking


async def delete_booking(session: AsyncSession, booking: Booking) -> None:
    await session.delete(booking)
    await session.commit()

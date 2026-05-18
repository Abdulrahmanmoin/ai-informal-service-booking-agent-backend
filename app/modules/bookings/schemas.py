from datetime import datetime
from decimal import Decimal

from sqlmodel import SQLModel

from app.modules.bookings.models import BookingBase, BookingStatus


class BookingCreate(BookingBase):
    """POST /bookings payload."""


class BookingRead(BookingBase):
    id: int
    created_at: datetime
    updated_at: datetime


class BookingUpdate(SQLModel):
    """PATCH /bookings/{id} — every field optional."""

    service_request_id: int | None = None
    provider_id: int | None = None
    scheduled_time: datetime | None = None
    status: BookingStatus | None = None
    price: Decimal | None = None

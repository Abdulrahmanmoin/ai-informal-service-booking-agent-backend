from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import Column, Numeric, String
from sqlmodel import Field, SQLModel


class BookingStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    ASSIGNED = "assigned"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class BookingBase(SQLModel):
    service_request_id: int = Field(foreign_key="service_requests.id", index=True)
    provider_id: int = Field(foreign_key="providers.id", index=True)
    scheduled_time: datetime
    status: BookingStatus = Field(
        default=BookingStatus.PENDING,
        sa_column=Column(String(16), nullable=False, index=True),
    )
    price: Decimal = Field(sa_column=Column(Numeric(10, 2), nullable=False))


class Booking(BookingBase, table=True):
    __tablename__ = "bookings"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)},
        nullable=False,
    )

from datetime import datetime
from decimal import Decimal

from sqlmodel import SQLModel

from app.modules.providers.models import ProviderBase


class ProviderCreate(ProviderBase):
    """POST /providers payload."""


class ProviderRead(ProviderBase):
    id: int
    created_at: datetime
    updated_at: datetime


class ProviderUpdate(SQLModel):
    """PATCH /providers/{id} — every field optional."""

    user_id: int | None = None
    service_type: str | None = None
    description: str | None = None
    experience_years: int | None = None
    rating: float | None = None
    is_available: bool | None = None
    latitude: float | None = None
    longitude: float | None = None
    city: str | None = None
    hourly_rate: Decimal | None = None

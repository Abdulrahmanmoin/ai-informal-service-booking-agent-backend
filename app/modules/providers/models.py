from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import Column, Numeric
from sqlmodel import Field, SQLModel


class ProviderBase(SQLModel):
    user_id: int = Field(foreign_key="users.id", index=True)
    service_type: str = Field(index=True, max_length=64)
    description: str | None = Field(default=None)
    experience_years: int = Field(default=0, ge=0)
    rating: float | None = Field(default=None, ge=0.0, le=5.0)
    is_available: bool = Field(default=True)
    latitude: float
    longitude: float
    city: str = Field(index=True, max_length=128)
    hourly_rate: Decimal = Field(sa_column=Column(Numeric(10, 2), nullable=False))


class Provider(ProviderBase, table=True):
    __tablename__ = "providers"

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

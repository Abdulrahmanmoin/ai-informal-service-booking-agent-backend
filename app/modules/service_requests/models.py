from enum import Enum
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from sqlmodel import SQLModel, Field, Column, DateTime, String, Text

class UrgencyLevel(str, Enum):
    NORMAL = "normal"
    URGENT = "urgent"
    BUDGET = "budget"
    PREMIUM = "premium"

class ServiceRequestStatus(str, Enum):
    PENDING = "pending"
    MATCHING = "matching"
    MATCHED = "matched"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"

class ServiceRequestBase(SQLModel):
    customer_id: UUID = Field(foreign_key="user.id", index=True)
    service_type: str = Field(index=True)
    latitude: float
    longitude: float
    requested_time: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    urgency_level: UrgencyLevel = Field(
        default=UrgencyLevel.NORMAL,
        sa_column=Column(String(20), nullable=False)
    )
    status: ServiceRequestStatus = Field(
        default=ServiceRequestStatus.PENDING,
        sa_column=Column(String(20), nullable=False, index=True)
    )
    description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    ai_reasoning: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

class ServiceRequest(ServiceRequestBase, table=True):
    __tablename__ = "service_requests"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True), 
            nullable=False, 
            onupdate=lambda: datetime.now(timezone.utc)
        )
    )

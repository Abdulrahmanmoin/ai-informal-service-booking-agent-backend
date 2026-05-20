from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel
from .models import ServiceRequestStatus, UrgencyLevel

class ServiceRequestCreate(BaseModel):
    service_type: str
    latitude: float
    longitude: float
    requested_time: datetime
    urgency_level: UrgencyLevel = UrgencyLevel.NORMAL
    description: Optional[str] = None

class ServiceRequestUpdate(BaseModel):
    status: Optional[ServiceRequestStatus] = None
    ai_reasoning: Optional[str] = None

class ServiceRequestResponse(BaseModel):
    id: int
    customer_id: UUID
    service_type: str
    latitude: float
    longitude: float
    requested_time: datetime
    urgency_level: UrgencyLevel
    status: ServiceRequestStatus
    description: Optional[str]
    ai_reasoning: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

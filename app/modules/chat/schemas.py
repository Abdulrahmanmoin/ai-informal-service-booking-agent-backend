from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from .models import SessionType

class ChatMessageBase(BaseModel):
    content: str

class ChatMessageCreate(ChatMessageBase):
    session_id: UUID

class ChatMessageRead(ChatMessageBase):
    id: UUID
    session_id: UUID
    sender_id: Optional[UUID]
    is_ai: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ChatSessionRead(BaseModel):
    id: UUID
    booking_id: Optional[UUID]
    customer_id: Optional[UUID]
    provider_id: Optional[UUID]
    service_category: Optional[str]
    session_type: SessionType
    created_at: datetime

    class Config:
        from_attributes = True

class ChatSessionCreate(BaseModel):
    booking_id: Optional[UUID] = None
    customer_id: Optional[UUID] = None
    provider_id: Optional[UUID] = None
    service_category: Optional[str] = None
    session_type: SessionType
    participant_ids: List[UUID]

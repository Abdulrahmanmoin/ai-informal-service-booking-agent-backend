from enum import Enum
from uuid import UUID, uuid4
from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field, Column, DateTime

class NotificationType(str, Enum):
    BOOKING = "booking"
    CHAT = "chat"
    SYSTEM = "system"
    REMINDER = "reminder"

class Notification(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", index=True)
    
    title: str
    message: str
    notification_type: NotificationType = Field(default=NotificationType.SYSTEM)
    is_read: bool = Field(default=False)
    
    # Optional context
    link_id: Optional[UUID] = Field(default=None) # Can be booking_id or session_id
    
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

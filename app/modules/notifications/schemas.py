from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from .models import NotificationType

class NotificationBase(BaseModel):
    title: str
    message: str
    notification_type: NotificationType
    link_id: Optional[UUID] = None

class NotificationCreate(NotificationBase):
    user_id: UUID

class NotificationRead(NotificationBase):
    id: UUID
    user_id: UUID
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True

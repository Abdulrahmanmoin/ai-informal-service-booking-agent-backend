from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.db import get_session
from app.modules.auth.dependencies import get_current_active_user
from .schemas import NotificationRead
from .crud import get_user_notifications, mark_notification_as_read, mark_all_as_read

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications"])

@router.get("/", response_model=List[NotificationRead])
async def list_notifications(
    limit: int = 20,
    unread_only: bool = False,
    db: AsyncSession = Depends(get_session),
    current_user = Depends(get_current_active_user)
):
    """List notifications for the current user."""
    return await get_user_notifications(db, current_user.id, limit, unread_only)

@router.patch("/{notification_id}/read", response_model=NotificationRead)
async def read_notification(
    notification_id: UUID,
    db: AsyncSession = Depends(get_session),
    current_user = Depends(get_current_active_user)
):
    """Mark a specific notification as read."""
    return await mark_notification_as_read(db, notification_id)

@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def read_all_notifications(
    db: AsyncSession = Depends(get_session),
    current_user = Depends(get_current_active_user)
):
    """Mark all notifications as read for the current user."""
    await mark_all_as_read(db, current_user.id)
    return None

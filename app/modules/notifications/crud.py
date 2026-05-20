from uuid import UUID
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from .models import Notification
from .schemas import NotificationCreate

async def create_notification(db: AsyncSession, obj_in: NotificationCreate) -> Notification:
    db_obj = Notification(**obj_in.model_dump())
    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj

async def get_user_notifications(
    db: AsyncSession, 
    user_id: UUID, 
    limit: int = 20, 
    unread_only: bool = False
) -> List[Notification]:
    statement = select(Notification).where(Notification.user_id == user_id)
    if unread_only:
        statement = statement.where(Notification.is_read == False)
    statement = statement.order_by(Notification.created_at.desc()).limit(limit)
    result = await db.execute(statement)
    return list(result.scalars().all())

async def mark_notification_as_read(db: AsyncSession, notification_id: UUID) -> Optional[Notification]:
    statement = update(Notification).where(Notification.id == notification_id).values(is_read=True)
    await db.execute(statement)
    await db.commit()
    return await db.get(Notification, notification_id)

async def mark_all_as_read(db: AsyncSession, user_id: UUID):
    statement = update(Notification).where(Notification.user_id == user_id).values(is_read=True)
    await db.execute(statement)
    await db.commit()

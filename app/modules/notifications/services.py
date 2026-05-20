from uuid import UUID
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from .schemas import NotificationCreate
from .crud import create_notification
from .models import NotificationType
from app.modules.chat.manager import manager as ws_manager

class NotificationService:
    @staticmethod
    async def send_notification(
        db: AsyncSession,
        user_id: UUID,
        title: str,
        message: str,
        n_type: NotificationType = NotificationType.SYSTEM,
        link_id: Optional[UUID] = None
    ):
        """
        Main entry point for sending a notification.
        1. Saves to DB for history.
        2. Attempts real-time push via WebSocket.
        """
        # 1. Persist to DB
        obj_in = NotificationCreate(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=n_type,
            link_id=link_id
        )
        db_notification = await create_notification(db, obj_in)
        
        # 2. Push to WebSocket (Simulated In-App Push)
        # We reuse the chat manager's connection mapping for simplicity
        push_data = {
            "type": "NOTIFICATION",
            "data": {
                "id": str(db_notification.id),
                "title": db_notification.title,
                "message": db_notification.message,
                "notification_type": db_notification.notification_type,
                "link_id": str(db_notification.link_id) if db_notification.link_id else None,
                "created_at": db_notification.created_at.isoformat()
            }
        }
        await ws_manager.send_personal_message(push_data, user_id)
        
        return db_notification

    @staticmethod
    async def simulate_out_of_app_alert(title: str, message: str, phone_number: str):
        """
        Simulates an SMS or Push Notification when the user is offline.
        For hackathon purposes, this just logs to console or a special 'system' log.
        """
        print(f"--- [SIMULATED ALERT to {phone_number}] ---")
        print(f"Title: {title}")
        print(f"Message: {message}")
        print("------------------------------------------")

notification_service = NotificationService()

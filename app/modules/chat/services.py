from uuid import UUID
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from .models import ChatSession, ChatMessage, ChatParticipant, SessionType
from .schemas import ChatSessionCreate, ChatMessageCreate
from .crud import create_chat_session, create_chat_message
from .manager import manager

async def initiate_ai_chat(
    db: AsyncSession,
    recipient_id: UUID,
    content: str,
    booking_id: Optional[UUID] = None,
    service_category: Optional[str] = None
) -> ChatMessage:
    """
    Allows the AI/System to proactively start a chat with a user (usually a Provider).
    """
    # 1. Create a new H2AI session
    session_in = ChatSessionCreate(
        booking_id=booking_id,
        provider_id=recipient_id, # In outreach, recipient is usually the provider
        service_category=service_category,
        session_type=SessionType.H2AI,
        participant_ids=[recipient_id]
    )
    session = await create_chat_session(db, session_in)
    
    # 2. Create the initial AI message
    msg_in = ChatMessageCreate(session_id=session.id, content=content)
    db_msg = await create_chat_message(db, msg_in, sender_id=None, is_ai=True)
    
    # 3. Push to WebSocket if recipient is online
    msg_data = {
        "id": str(db_msg.id),
        "session_id": str(db_msg.session_id),
        "sender_id": None,
        "content": db_msg.content,
        "is_ai": True,
        "created_at": db_msg.created_at.isoformat()
    }
    await manager.send_personal_message(msg_data, recipient_id)
    
    return db_msg

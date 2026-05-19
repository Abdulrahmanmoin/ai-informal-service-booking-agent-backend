from uuid import UUID
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import ChatSession, ChatMessage, ChatParticipant, SessionType
from .schemas import ChatSessionCreate, ChatMessageCreate

async def create_chat_session(db: AsyncSession, session_in: ChatSessionCreate) -> ChatSession:
    db_session = ChatSession(
        booking_id=session_in.booking_id,
        customer_id=session_in.customer_id,
        provider_id=session_in.provider_id,
        service_category=session_in.service_category,
        session_type=session_in.session_type
    )
    db.add(db_session)
    await db.commit()
    await db.refresh(db_session)
    
    # Add participants
    for user_id in session_in.participant_ids:
        participant = ChatParticipant(session_id=db_session.id, user_id=user_id)
        db.add(participant)
    
    await db.commit()
    return db_session

async def get_session_participants(db: AsyncSession, session_id: UUID) -> List[UUID]:
    statement = select(ChatParticipant.user_id).where(ChatParticipant.session_id == session_id)
    result = await db.execute(statement)
    return list(result.scalars().all())

async def create_chat_message(
    db: AsyncSession, 
    message_in: ChatMessageCreate, 
    sender_id: Optional[UUID] = None,
    is_ai: bool = False
) -> ChatMessage:
    db_message = ChatMessage(
        session_id=message_in.session_id,
        sender_id=sender_id,
        content=message_in.content,
        is_ai=is_ai
    )
    db.add(db_message)
    await db.commit()
    await db.refresh(db_message)
    return db_message

async def get_session_messages(
    db: AsyncSession, 
    session_id: UUID, 
    limit: int = 50, 
    offset: int = 0
) -> List[ChatMessage]:
    statement = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(statement)
    # Return in chronological order
    messages = list(result.scalars().all())
    messages.reverse()
    return messages

async def get_user_sessions(db: AsyncSession, user_id: UUID) -> List[ChatSession]:
    statement = (
        select(ChatSession)
        .join(ChatParticipant)
        .where(ChatParticipant.user_id == user_id)
    )
    result = await db.execute(statement)
    return list(result.scalars().all())

async def get_chat_session(db: AsyncSession, session_id: UUID) -> Optional[ChatSession]:
    return await db.get(ChatSession, session_id)

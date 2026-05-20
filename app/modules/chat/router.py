from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.db import get_session
from app.modules.auth.dependencies import get_current_active_user
from app.modules.auth.ws_dependency import get_current_user_ws
from .models import ChatSession, ChatMessage, SessionType
from .schemas import ChatSessionRead, ChatSessionCreate, ChatMessageRead, ChatMessageCreate
from .crud import (
    create_chat_session, 
    get_session_messages, 
    get_user_sessions, 
    create_chat_message,
    get_session_participants,
    get_chat_session
)
from .manager import manager

router = APIRouter(prefix="/api/v1/chat", tags=["Chat"])

@router.post("/sessions", response_model=ChatSessionRead)
async def start_chat_session(
    session_in: ChatSessionCreate,
    db: AsyncSession = Depends(get_session),
    current_user = Depends(get_current_active_user)
):
    """Create a new chat session."""
    return await create_chat_session(db, session_in)

@router.get("/sessions", response_model=List[ChatSessionRead])
async def list_user_sessions(
    db: AsyncSession = Depends(get_session),
    current_user = Depends(get_current_active_user)
):
    """List all chat sessions for the current user."""
    return await get_user_sessions(db, current_user.id)

@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageRead])
async def read_session_messages(
    session_id: UUID,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_session),
    current_user = Depends(get_current_active_user)
):
    """Get message history for a session."""
    return await get_session_messages(db, session_id, limit, offset)

@router.websocket("/ws/{session_id}")
async def chat_websocket_endpoint(
    websocket: WebSocket,
    session_id: UUID,
    token: str,
    db: AsyncSession = Depends(get_session)
):
    # WS Authentication using token from query param
    user = await get_current_user_ws(websocket, db, token)
    if not user:
        return

    # Check if session exists and user is a participant
    session = await get_chat_session(db, session_id)
    if not session:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    participants = await get_session_participants(db, session_id)
    if user.id not in participants:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(websocket, user.id)
    
    try:
        while True:
            # Wait for messages from the client
            data = await websocket.receive_json()
            content = data.get("content")
            
            if content:
                # 1. Save message to DB
                msg_in = ChatMessageCreate(session_id=session_id, content=content)
                db_msg = await create_chat_message(db, msg_in, sender_id=user.id)
                
                # 2. Broadcast to all participants in the session
                msg_data = {
                    "id": str(db_msg.id),
                    "session_id": str(db_msg.session_id),
                    "sender_id": str(db_msg.sender_id),
                    "content": db_msg.content,
                    "is_ai": db_msg.is_ai,
                    "created_at": db_msg.created_at.isoformat()
                }
                await manager.broadcast_to_session(msg_data, participants)
                
                # 3. AI Processing (if applicable)
                if session.session_type == SessionType.H2AI:
                    # TODO: Trigger AI Agent reasoning
                    # For now, let's simulate a simple AI acknowledgment
                    ai_content = f"AI received your message: {content}. (Reasoning engine placeholder)"
                    ai_msg_in = ChatMessageCreate(session_id=session_id, content=ai_content)
                    db_ai_msg = await create_chat_message(db, ai_msg_in, is_ai=True)
                    
                    ai_msg_data = {
                        "id": str(db_ai_msg.id),
                        "session_id": str(db_ai_msg.session_id),
                        "sender_id": None,
                        "content": db_ai_msg.content,
                        "is_ai": True,
                        "created_at": db_ai_msg.created_at.isoformat()
                    }
                    await manager.broadcast_to_session(ai_msg_data, participants)

    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id)

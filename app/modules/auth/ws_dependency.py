from fastapi import WebSocket, Query, Depends, status
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_session
from app.core.config import settings
from app.modules.users.models import User
from app.modules.users.crud import get_user_by_id
from .security import ALGORITHM, SECRET_KEY
from uuid import UUID

async def get_current_user_ws(
    websocket: WebSocket,
    db: AsyncSession,
    token: str = Query(...)
) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None or payload.get("type") != "access":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return None
            
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    
    user = await get_user_by_id(db, UUID(user_id))
    if user is None or not user.is_active:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
        
    return user

from enum import Enum
from uuid import UUID, uuid4
from datetime import datetime, timezone
from typing import Optional, List
from sqlmodel import SQLModel, Field, Column, DateTime, Relationship

class SessionType(str, Enum):
    H2H = "h2h"   # Human to Human (Customer-Provider)
    H2AI = "h2ai" # Human to AI (Customer-AI or Provider-AI)

class ChatSession(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    booking_id: Optional[UUID] = Field(default=None, index=True)
    
    # Context fields for the AI
    customer_id: Optional[UUID] = Field(default=None, index=True)
    provider_id: Optional[UUID] = Field(default=None, index=True)
    service_category: Optional[str] = Field(default=None, index=True)
    
    session_type: SessionType = Field(default=SessionType.H2H)
    
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    
    messages: List["ChatMessage"] = Relationship(back_populates="session")

class ChatMessage(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    session_id: UUID = Field(foreign_key="chatsession.id", index=True)
    sender_id: Optional[UUID] = Field(default=None, index=True) # Null if AI
    
    content: str
    is_ai: bool = Field(default=False)
    
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    
    session: ChatSession = Relationship(back_populates="messages")

# Link table for participants
class ChatParticipant(SQLModel, table=True):
    session_id: UUID = Field(foreign_key="chatsession.id", primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", primary_key=True)

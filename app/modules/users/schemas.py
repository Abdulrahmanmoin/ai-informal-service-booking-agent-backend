from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from .models import UserRole

class UserBaseSchema(BaseModel):
    full_name: str
    email: EmailStr
    phone_number: Optional[str] = None
    profile_image_url: Optional[str] = None
    role: UserRole = UserRole.CUSTOMER
    date_of_birth: Optional[datetime] = None

class UserCreate(UserBaseSchema):
    password: str = Field(..., min_length=8)

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    profile_image_url: Optional[str] = None
    date_of_birth: Optional[datetime] = None
    is_active: Optional[bool] = None

class UserResponse(UserBaseSchema):
    id: UUID
    is_verified: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

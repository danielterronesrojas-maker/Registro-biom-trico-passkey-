from __future__ import annotations
import uuid
from datetime import datetime
from pydantic import EmailStr, BaseModel

class UserBase(BaseModel):
    email: EmailStr
    full_name: str | None = None

class UserCreate(UserBase):
    pass

class UserRead(UserBase):
    id: uuid.UUID
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        orm_mode = True
from __future__ import annotations
import uuid
from datetime import datetime
from pydantic import BaseModel

class QrTokenGenerateRequest(BaseModel):
    user_id: uuid.UUID
    ttl_seconds: int | None = 120

class QrTokenRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    token: str
    expires_at: datetime
    is_used: bool
    used_at: datetime | None = None
    qr_url: str | None = None

    class Config:
        from_attributes = True


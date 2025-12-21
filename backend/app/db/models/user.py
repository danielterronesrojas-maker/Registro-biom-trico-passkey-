from __future__ import annotations

import uuid
from typing import List, TYPE_CHECKING

from sqlalchemy import Boolean, String, DateTime, func

if TYPE_CHECKING:
    from .qr_token import QrToken

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.models.webauthn_credential import WebAuthnCredential
from app.db.models.qr_token import QrToken
from app.db.models.audit_log import AuditLog

from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="USER", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now(), nullable=False)

    webauthn_credentials: Mapped[List[WebAuthnCredential]] = relationship(
        "WebAuthnCredential", back_populates="user", cascade="all, delete-orphan"
    )

    qr_tokens: Mapped[List[QrToken]] = relationship(
        "QrToken", back_populates="user", cascade="all, delete-orphan"
    )

    audit_logs: Mapped[List[AuditLog]] = relationship(
        "AuditLog", back_populates="user", cascade="all, delete-orphan"
    )
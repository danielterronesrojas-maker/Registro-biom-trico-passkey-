from __future__ import annotations
import uuid
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.db.models.user import User
from app.db.models.qr_token import QrToken
from app.schemas.qr_token import QrTokenGenerateRequest, QrTokenRead

router = APIRouter()

@router.post("/generate", response_model=QrTokenRead, status_code=status.HTTP_201_CREATED)
def generate_qr(
    payload: QrTokenGenerateRequest,
    request: Request,
    db: Session = Depends(get_db_session)
):
    stmt = select(User).where(User.id == payload.user_id)
    user = db.execute(stmt).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    ttl = payload.ttl_seconds or 120

    token_str = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(seconds=ttl)

    qr_token = QrToken(
        user_id=user.id,
        token=token_str,
        expires_at=expires_at
    )
    db.add(qr_token)
    db.commit()
    db.refresh(qr_token)

    qr_url = str(request.url_for("validate_qr", token=qr_token.token))

    return QrTokenRead(
        id=qr_token.id,
        user_id=qr_token.user_id,
        token=qr_token.token,
        expires_at=qr_token.expires_at,
        is_used=qr_token.is_used,
        used_at=qr_token.used_at,
        qr_url=qr_url
    )

@router.get("/validate/{token}", name="validate_qr")
def validate_qr(
    token: str,
    db: Session = Depends(get_db_session)
):
    stmt =select(QrToken).where(QrToken.token == token)
    qr_token = db.execute(stmt).scalar_one_or_none()
    if not qr_token:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="QR token not found")
    
    now = datetime.now(timezone.utc)

    if qr_token.expires_at < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="QR token has expired")
    
    if qr_token.is_used:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="QR token has already been used")
    
    qr_token.is_used = True
    qr_token.used_at = now
    db.commit()
    db.refresh(qr_token)

    user= qr_token.user
    

    return {
        "valid": True,
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name
        },
        "used_at": qr_token.used_at
    }
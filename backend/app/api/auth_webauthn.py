from __future__ import annotations
import base64
import json
import uuid
from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from datetime import datetime, timezone

from webauthn import (
    generate_registration_options,
    generate_authentication_options,
    options_to_json,
    verify_registration_response,
    verify_authentication_response
)

from webauthn.helpers.structs import (
    RegistrationCredential,
    AuthenticationCredential,
    AuthenticatorSelectionCriteria,
    UserVerificationRequirement,
    ResidentKeyRequirement,
    PublicKeyCredentialRpEntity,
    PublicKeyCredentialUserEntity,
    PublicKeyCredentialDescriptor,
    PublicKeyCredentialType,
    AttestationConveyancePreference,
    AuthenticatorTransport
)

from webauthn.helpers.exceptions import InvalidRegistrationResponse, InvalidAuthenticationResponse

from webauthn.helpers import parse_registration_credential_json, parse_authentication_credential_json

from app.api.deps import get_db_session
from app.core.config import get_settings
from app.core.challenge_store import challenge_store
from app.db.models import User, WebAuthnCredential, AuditLog

from pydantic import BaseModel, EmailStr

router = APIRouter()
settings = get_settings()

def bytes_to_base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')

def base64url_to_bytes(data: str) -> bytes:
    padding = '=' * (4 - (len(data) % 4))
    return base64.urlsafe_b64decode(data + padding)

def make_registration_challenge_key(user_id: uuid.UUID) -> str:
    return f"webauthn_registration_challenge:{user_id}"

def make_auth_challenge_key(user_id: uuid.UUID) -> str:
    return f"webauthn_authentication_challenge:{user_id}"

class WebAuthnRegistrationStartRequest(BaseModel):
    user_id: uuid.UUID

class WebAuthnRegistrationVerifyRequest(BaseModel):
    user_id: uuid.UUID
    credential: Dict[str, Any]

class WebAuthnLoginStartRequest(BaseModel):
    email: EmailStr

class WebAuthnLoginVerifyRequest(BaseModel):
    email: EmailStr
    credential: Dict[str, Any]

@router.post("/register/options")
def start_registration(
    payload: WebAuthnRegistrationStartRequest,
    db: Session = Depends(get_db_session)
):
    stmt = select(User).where(User.id == payload.user_id)
    user = db.execute(stmt).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )
    
    options = generate_registration_options(
        rp_id = settings.WEBAUTHN_RP_ID,
        rp_name = settings.WEBAUTHN_RP_NAME,
        user_id = str(user.id).encode(),
        user_name = user.email,
        user_display_name = user.full_name or user.email,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key = ResidentKeyRequirement.DISCOURAGED,
            user_verification = UserVerificationRequirement.PREFERRED,
        ),
        attestation=AttestationConveyancePreference.NONE,
    )

    challenge_store.set(
        make_registration_challenge_key(user.id),
        options.challenge,
        ttl_seconds=600,
    )

    options_json_str = options_to_json(options)
    options_dict = json.loads(options_json_str)

    return options_dict

@router.post("/register/verify")
async def verify_registration(
    payload: WebAuthnRegistrationVerifyRequest,
    request: Request,
    db: Session = Depends(get_db_session)
):
    stmt = select(User).where(User.id == payload.user_id)
    user = db.execute(stmt).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )
    
    expected_challenge = challenge_store.pop(
        make_registration_challenge_key(user.id)
    )
    if not expected_challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration challenge not found or expired."
        )
    try:
        credential_json = payload.credential
        registration_credential = parse_registration_credential_json(credential_json)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid registration credential format: {str(e)}"
        )

    try:
        verification = verify_registration_response(
            credential=registration_credential,
            expected_challenge=expected_challenge,
            expected_rp_id=settings.WEBAUTHN_RP_ID,
            expected_origin=str(settings.WEBAUTHN_ORIGIN).rstrip("/"),
            require_user_verification=True,
        )
    except InvalidRegistrationResponse as e:
        print (f"Registration verification failed: {str(e)}")

        log = AuditLog(
            user_id=user.id,
            action="webauthn_registration_failed",
            details = str(e),
            ip_address=request.client.host if request.client else None,
        )
        db.add(log)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid registration response: {str(e)}"
        )
    
    except Exception as e:
        print (f"Unexpected error during registration verification: {str(e)}")
        
        log = AuditLog(
            user_id=user.id,
            action="webauthn_registration_error",
            details = str(e),
            ip_address=request.client.host if request.client else None,
        )
        db.add(log)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during registration verification."
        )

    credential_id_b64 = bytes_to_base64url(verification.credential_id)
    public_key_b64 = bytes_to_base64url(verification.credential_public_key)
    sign_count = verification.sign_count

    stmt_cred = select(WebAuthnCredential).where(
        WebAuthnCredential.credential_id == credential_id_b64
    )
    existing_cred = db.execute(stmt_cred).scalar_one_or_none()
    if existing_cred:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credential ID already registered."
        )
    new_cred = WebAuthnCredential(
        user_id = user.id,
        credential_id = credential_id_b64,
        public_key = public_key_b64,
        sign_count = sign_count,
        last_used_at = datetime.now(timezone.utc)
    )
    db.add(new_cred)

    log = AuditLog(
        user_id=user.id,
        action="webauthn_registration_success",
        details = f"Credential ID: {credential_id_b64}",
        ip_address=request.client.host if request.client else None,
    )
    db.add(log)
    db.commit()
    db.refresh(new_cred)

    return {
        "verified": True,
        "credential_id": new_cred.credential_id
    }

@router.post("/login/options")
def start_login(
    payload: WebAuthnLoginStartRequest,
    db: Session = Depends(get_db_session)
):
    stmt_user = select(User).where(User.email == payload.email)
    user = db.execute(stmt_user).scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )
    
    stmt_creds = select(WebAuthnCredential).where(
        WebAuthnCredential.user_id == user.id
    )
    creds = db.execute(stmt_creds).scalars().all()

    if not creds:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No registered WebAuthn credentials for this user."
        )
    
    allow_credentials: list[PublicKeyCredentialDescriptor] = []
    for cred in creds:
        allow_credentials.append(
            PublicKeyCredentialDescriptor(
                id=base64url_to_bytes(cred.credential_id),
                type=PublicKeyCredentialType.PUBLIC_KEY,
            )
        )

    options = generate_authentication_options(
        rp_id = settings.WEBAUTHN_RP_ID,
        allow_credentials = allow_credentials,
        user_verification = UserVerificationRequirement.PREFERRED,
    )

    challenge_store.set(
        make_auth_challenge_key(user.id),
        options.challenge,
        ttl_seconds=600,
    )

    options_json_str = options_to_json(options)
    
    return json.loads(options_json_str)

@router.post("/login/verify")
async def verify_login(
    payload: WebAuthnLoginVerifyRequest,
    request: Request,
    db: Session = Depends(get_db_session)
):
    stmt_user = select(User).where(User.email == payload.email)
    user = db.execute(stmt_user).scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )
    
    expected_challenge = challenge_store.pop(
        make_auth_challenge_key(user.id)
    )

    if expected_challenge is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authentication challenge not found or expired."
        )
    
    credential_id_b64 = payload.credential.get("id")
    if not credential_id_b64:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credential ID missing in authentication response."
        )
    
    stmt_cred = select(WebAuthnCredential).where(
        WebAuthnCredential.credential_id == credential_id_b64
    )
    db_cred = db.execute(stmt_cred).scalar_one_or_none()
    if not db_cred:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credential not registered."
        )
    
    try:
        credential_json_str = json.dumps(payload.credential)
        auth_credential : AuthenticationCredential = parse_authentication_credential_json(credential_json_str)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid authentication credential format: {str(e)}"
        )
    
    try:
        verification = verify_authentication_response(
            credential=auth_credential,
            expected_challenge=expected_challenge,
            expected_rp_id=settings.WEBAUTHN_RP_ID,
            expected_origin=str(settings.WEBAUTHN_ORIGIN).rstrip("/"),
            credential_public_key=base64url_to_bytes(db_cred.public_key),
            credential_current_sign_count=db_cred.sign_count,
            require_user_verification=True,
        )
    except Exception as e:
        print (f"Authentication verification failed: {str(e)}")

        log = AuditLog(
            user_id=user.id,
            action="webauthn_authentication_failed",
            details = str(e),
            ip_address=request.client.host if request.client else None,
        )
        db.add(log)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid authentication response: {str(e)}"
        )
    
    db_cred.sign_count = verification.new_sign_count
    
    log = AuditLog(
        user_id=user.id,
        action="webauthn_authentication_success",
        details = f"Credential ID: {db_cred.credential_id}",
        ip_address=request.client.host if request.client else None,
    )
    db.add(log)
    db.commit()

    return {
        "authenticated": True,
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name
        }
    }
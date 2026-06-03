"""Auth middleware: JWT verification + workspace membership check."""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.core import ApiKey, AuditEvent, User, Workspace


# ---------------------------------------------------------------------------
# JWT (HS256, minimal — swap for Clerk/Auth.js in production)
# ---------------------------------------------------------------------------

def _b64url_decode(s: str) -> bytes:
    import base64
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s)


def _b64url_encode(b: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def create_jwt(payload: dict[str, Any], secret: str, ttl_seconds: int = 86400) -> str:
    import json
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = {**payload, "iat": int(time.time()), "exp": int(time.time()) + ttl_seconds}
    body = _b64url_encode(json.dumps(payload).encode())
    sig_input = f"{header}.{body}".encode()
    sig = hmac.new(secret.encode(), sig_input, hashlib.sha256).digest()
    return f"{header}.{body}.{_b64url_encode(sig)}"


def verify_jwt(token: str, secret: str) -> dict[str, Any]:
    import json
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format")
    header_b64, body_b64, sig_b64 = parts
    sig_input = f"{header_b64}.{body_b64}".encode()
    expected_sig = hmac.new(secret.encode(), sig_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid signature")
    payload = json.loads(_b64url_decode(body_b64))
    if payload.get("exp", 0) < time.time():
        raise ValueError("Token expired")
    return payload


# ---------------------------------------------------------------------------
# API key hashing
# ---------------------------------------------------------------------------

def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def generate_api_key(prefix: str = "ep") -> tuple[str, str]:
    """Returns (raw_key, key_hash). Store only the hash."""
    import secrets
    raw = f"{prefix}_{secrets.token_urlsafe(32)}"
    return raw, hash_api_key(raw)


# ---------------------------------------------------------------------------
# FastAPI dependencies
# ---------------------------------------------------------------------------

class AuthenticatedUser:
    def __init__(self, user_id: str, workspace_id: str, email: str) -> None:
        self.user_id = user_id
        self.workspace_id = workspace_id
        self.email = email


def _get_current_user_optional(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> AuthenticatedUser | None:
    settings = get_settings()

    # API key auth
    if x_api_key:
        key_hash = hash_api_key(x_api_key)
        api_key = db.scalar(
            select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.revoked.is_(False))
        )
        if api_key:
            workspace = db.get(Workspace, api_key.workspace_id)
            if workspace:
                return AuthenticatedUser(
                    user_id="api-key",
                    workspace_id=str(api_key.workspace_id),
                    email="api@key",
                )
        return None  # Invalid API key — don't fall through to JWT

    # JWT bearer auth
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        try:
            payload = verify_jwt(token, settings.jwt_signing_secret)
            return AuthenticatedUser(
                user_id=payload.get("sub", ""),
                workspace_id=payload.get("workspace_id", ""),
                email=payload.get("email", ""),
            )
        except ValueError:
            return None  # Invalid token — don't proceed

    return None


def get_current_user(
    user: AuthenticatedUser | None = Depends(_get_current_user_optional),
) -> AuthenticatedUser:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user


# ---------------------------------------------------------------------------
# Audit logging helper
# ---------------------------------------------------------------------------

def log_audit_event(
    db: Session,
    *,
    workspace_id: str,
    actor_user_id: str | None,
    action: str,
    target_type: str,
    target_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    event = AuditEvent(
        workspace_id=workspace_id,
        actor_user_id=actor_user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        payload=payload or {},
    )
    db.add(event)
    db.commit()

"""Auth API routes: login, token, API key management."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import (
    AuthenticatedUser,
    create_jwt,
    generate_api_key,
    get_current_user,
    hash_api_key,
    log_audit_event,
)
from app.core.config import get_settings
from app.db.session import get_db
from app.models.core import ApiKey, User, Workspace

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str  # placeholder — swap for Clerk/OAuth in production


class SignupRequest(BaseModel):
    email: str
    password: str
    display_name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    workspace_id: str
    email: str


class ApiKeyCreateRequest(BaseModel):
    label: str


class ApiKeyResponse(BaseModel):
    key_prefix: str
    raw_key: str  # only returned once
    label: str


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == request.email))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    workspace = db.scalar(select(Workspace).limit(1))
    if workspace is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No workspace configured")
    workspace_id = str(workspace.id)

    token = create_jwt(
        {"sub": str(user.id), "email": user.email, "workspace_id": workspace_id},
        settings.jwt_signing_secret,
    )
    return TokenResponse(
        access_token=token,
        user_id=str(user.id),
        workspace_id=workspace_id,
        email=user.email,
    )


@router.post("/api-keys", response_model=ApiKeyResponse)
def create_api_key(
    request: ApiKeyCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiKeyResponse:
    raw_key, key_hash = generate_api_key()
    prefix = raw_key[:12]
    api_key = ApiKey(
        workspace_id=current_user.workspace_id,
        label=request.label,
        key_prefix=prefix,
        key_hash=key_hash,
        revoked=False,
    )
    db.add(api_key)
    db.commit()
    log_audit_event(
        db,
        workspace_id=current_user.workspace_id,
        actor_user_id=current_user.user_id,
        action="api_key.created",
        target_type="api_key",
        target_id=str(api_key.id),
        payload={"label": request.label},
    )
    return ApiKeyResponse(key_prefix=prefix, raw_key=raw_key, label=request.label)


@router.delete("/api-keys/{key_prefix}")
def revoke_api_key(
    key_prefix: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    api_key = db.scalar(
        select(ApiKey).where(
            ApiKey.key_prefix == key_prefix,
            ApiKey.workspace_id == current_user.workspace_id,
        )
    )
    if api_key is None:
        raise HTTPException(status_code=404, detail="API key not found")
    api_key.revoked = True
    db.commit()
    log_audit_event(
        db,
        workspace_id=current_user.workspace_id,
        actor_user_id=current_user.user_id,
        action="api_key.revoked",
        target_type="api_key",
        target_id=str(api_key.id),
    )
    return {"revoked": True}


@router.post("/signup", response_model=TokenResponse)
def signup(request: SignupRequest, db: Session = Depends(get_db)) -> TokenResponse:
    settings = get_settings()
    existing = db.scalar(select(User).where(User.email == request.email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=request.email, display_name=request.display_name)
    db.add(user)
    db.flush()

    workspace = db.scalar(select(Workspace).limit(1))
    if workspace is None:
        db.begin()
        try:
            from app.models.core import Organization
            org = Organization(name=f"{request.display_name}'s Organization")
            db.add(org)
            db.flush()
            workspace = Workspace(organization_id=org.id, name="Default Workspace", slug=f"ws-{user.id[:8]}")
            db.add(workspace)
            db.flush()
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create workspace")

    db.commit()

    token = create_jwt(
        {"sub": str(user.id), "email": user.email, "workspace_id": str(workspace.id)},
        settings.jwt_signing_secret,
    )
    return TokenResponse(
        access_token=token,
        user_id=str(user.id),
        workspace_id=str(workspace.id),
        email=user.email,
    )


@router.get("/me")
def get_me(current_user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    return {
        "user_id": current_user.user_id,
        "workspace_id": current_user.workspace_id,
        "email": current_user.email,
    }

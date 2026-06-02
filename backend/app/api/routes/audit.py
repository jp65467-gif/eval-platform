"""Audit log API route."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, get_current_user
from app.db.session import get_db
from app.models.core import AuditEvent

router = APIRouter()


@router.get("")
def list_audit_events(
    limit: int = 50,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    events = list(
        db.scalars(
            select(AuditEvent)
            .where(AuditEvent.workspace_id == current_user.workspace_id)
            .order_by(AuditEvent.created_at.desc())
            .limit(min(limit, 200))
        )
    )
    return {
        "items": [
            {
                "id": str(e.id),
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "actor_user_id": str(e.actor_user_id) if e.actor_user_id else None,
                "payload": e.payload,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    }

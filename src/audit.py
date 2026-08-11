"""Lightweight audit trail helper for AR document actions."""

from typing import Optional

from sqlmodel import Session

from src.dataenum import ActionTypeEnum
from src.models import AuditEntry


def record_audit(
    session: Session,
    action: ActionTypeEnum,
    entity_type: str,
    entity_id: str,
    detail: Optional[str] = None,
) -> None:
    """Append an audit entry for the current transaction."""
    session.add(
        AuditEntry(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            detail=detail,
        )
    )

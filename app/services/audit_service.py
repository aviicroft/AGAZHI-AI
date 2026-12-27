"""Audit logging service for every AI, investigator, and system action."""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog

logger = logging.getLogger("agazhi.audit")


def log_audit(
    db: Session,
    actor: str,
    action: str,
    details: dict[str, Any] | str | None = None,
    case_id: int | None = None,
    conversation_id: int | None = None,
    commit: bool = True,
) -> AuditLog:
    """Persist an immutable audit log entry."""
    if isinstance(details, str):
        details_str = details
    else:
        details_str = json.dumps(details or {}, default=str, ensure_ascii=False)

    entry = AuditLog(
        actor=actor,
        action=action,
        details=details_str,
        case_id=case_id,
        conversation_id=conversation_id,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    logger.info("[%s] %s (case=%s, convo=%s)", actor, action, case_id, conversation_id)
    return entry

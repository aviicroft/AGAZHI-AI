"""Investigator approvals and audit log API routes."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Approval, AuditLog, Conversation
from app.schemas import ApprovalDecisionRequest, ApprovalOut, AuditLogOut
from app.security import verify_investigator_key
from app.services.audit_service import log_audit

router = APIRouter(tags=["Approvals & Audit"], dependencies=[Depends(verify_investigator_key)])


@router.get("/api/approvals", response_model=list[ApprovalOut])
def list_approvals(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[Approval]:
    q = db.query(Approval)
    if status_filter:
        q = q.filter(Approval.status == status_filter.upper())
    return q.order_by(Approval.id.desc()).all()


@router.post("/api/approvals/{approval_id}/decision", response_model=ApprovalOut)
def decide_approval(
    approval_id: int,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
) -> Approval:
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found.")

    approval.status = payload.decision
    approval.decided_by = payload.decided_by
    approval.decision_note = payload.note
    approval.decided_at = datetime.now(timezone.utc)

    convo = db.query(Conversation).filter(Conversation.id == approval.conversation_id).first()
    if convo and approval.action in {"start_conversation", "review_escalation_and_resume"}:
        if payload.decision == "APPROVED":
            convo.status = "ACTIVE"
            convo.ai_stopped = False
        else:
            convo.status = "PAUSED"
            convo.ai_stopped = True

    db.commit()
    db.refresh(approval)

    log_audit(
        db,
        actor="investigator",
        action=f"approval_{payload.decision.lower()}",
        case_id=approval.case_id,
        conversation_id=approval.conversation_id,
        details={
            "approval_id": approval.id,
            "requested_action": approval.action,
            "decided_by": payload.decided_by,
            "note": payload.note,
        },
    )
    return approval


@router.get("/api/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    case_id: int | None = Query(default=None),
    conversation_id: int | None = Query(default=None),
    actor: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    q = db.query(AuditLog)
    if case_id is not None:
        q = q.filter(AuditLog.case_id == case_id)
    if conversation_id is not None:
        q = q.filter(AuditLog.conversation_id == conversation_id)
    if actor:
        q = q.filter(AuditLog.actor == actor.lower())
    return q.order_by(AuditLog.id.desc()).limit(limit).all()

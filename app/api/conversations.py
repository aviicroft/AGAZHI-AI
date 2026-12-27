"""Conversation lifecycle, messaging, profile, and investigator control API routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.profiling_agent import ProfilingAgent
from app.database import get_db
from app.models import Approval, Case, Conversation, Message
from app.schemas import (
    ConversationActionRequest,
    ConversationCreate,
    ConversationOut,
    IndicatorOut,
    MessageCreate,
    MessageOut,
)
from app.security import verify_investigator_key
from app.services.audit_service import log_audit
from app.services.workflow_service import process_conversation_message

router = APIRouter(prefix="/api/conversations", tags=["Conversations"], dependencies=[Depends(verify_investigator_key)])
_profiler = ProfilingAgent()


def _get_convo_or_404(db: Session, conversation_id: int) -> Conversation:
    convo = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not convo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return convo


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, db: Session = Depends(get_db)) -> Conversation:
    case = db.query(Case).filter(Case.id == payload.case_id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")

    convo = Conversation(
        case_id=payload.case_id,
        platform=payload.platform,
        account_identifier=payload.account_identifier.strip(),
        status="PENDING_APPROVAL",
        objective=payload.objective.strip(),
        website_url=payload.website_url.strip() if payload.website_url else None,
        ai_stopped=False,
    )
    db.add(convo)
    db.commit()
    db.refresh(convo)

    # Create approval gate before autonomous AI engagement begins
    approval = Approval(
        case_id=convo.case_id,
        conversation_id=convo.id,
        requested_by=payload.requested_by,
        action="start_conversation",
        notes=f"Approve engagement on {convo.platform} account '{convo.account_identifier}'.",
        status="PENDING",
    )
    db.add(approval)
    db.commit()

    log_audit(
        db,
        actor="investigator",
        action="conversation_created_pending_approval",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={"platform": convo.platform, "account_identifier": convo.account_identifier},
    )
    return convo


@router.get("", response_model=list[ConversationOut])
def list_conversations(
    case_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[Conversation]:
    q = db.query(Conversation)
    if case_id is not None:
        q = q.filter(Conversation.case_id == case_id)
    if status_filter:
        q = q.filter(Conversation.status == status_filter.upper())
    return q.order_by(Conversation.id.desc()).all()


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)) -> Conversation:
    return _get_convo_or_404(db, conversation_id)


@router.post("/{conversation_id}/approve", response_model=ConversationOut)
def approve_conversation(
    conversation_id: int,
    payload: ConversationActionRequest = ConversationActionRequest(),
    db: Session = Depends(get_db),
) -> Conversation:
    convo = _get_convo_or_404(db, conversation_id)
    convo.status = "ACTIVE"
    convo.ai_stopped = False

    pending = (
        db.query(Approval)
        .filter(Approval.conversation_id == convo.id, Approval.status == "PENDING")
        .all()
    )
    now = datetime.now(timezone.utc)
    for ap in pending:
        ap.status = "APPROVED"
        ap.decided_by = payload.actor_name
        ap.decision_note = payload.note or "Approved via conversation endpoint."
        ap.decided_at = now

    db.commit()
    db.refresh(convo)

    log_audit(
        db,
        actor="investigator",
        action="conversation_approved",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={"actor_name": payload.actor_name, "note": payload.note},
    )
    return convo


@router.post("/{conversation_id}/pause", response_model=ConversationOut)
def pause_conversation(
    conversation_id: int,
    payload: ConversationActionRequest = ConversationActionRequest(),
    db: Session = Depends(get_db),
) -> Conversation:
    convo = _get_convo_or_404(db, conversation_id)
    convo.status = "PAUSED"
    db.commit()
    db.refresh(convo)

    log_audit(
        db,
        actor="investigator",
        action="conversation_paused",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={"actor_name": payload.actor_name, "note": payload.note},
    )
    return convo


@router.post("/{conversation_id}/resume", response_model=ConversationOut)
def resume_conversation(
    conversation_id: int,
    payload: ConversationActionRequest = ConversationActionRequest(),
    db: Session = Depends(get_db),
) -> Conversation:
    convo = _get_convo_or_404(db, conversation_id)
    convo.status = "ACTIVE"
    convo.ai_stopped = False
    db.commit()
    db.refresh(convo)

    log_audit(
        db,
        actor="investigator",
        action="conversation_resumed",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={"actor_name": payload.actor_name, "note": payload.note},
    )
    return convo


@router.post("/{conversation_id}/takeover", response_model=ConversationOut)
def takeover_conversation(
    conversation_id: int,
    payload: ConversationActionRequest = ConversationActionRequest(),
    db: Session = Depends(get_db),
) -> Conversation:
    convo = _get_convo_or_404(db, conversation_id)
    convo.ai_stopped = True
    convo.status = "PAUSED"
    db.commit()
    db.refresh(convo)

    log_audit(
        db,
        actor="investigator",
        action="investigator_takeover",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={"actor_name": payload.actor_name, "note": payload.note or "Human investigator took direct control."},
    )
    return convo


@router.post("/{conversation_id}/stop-ai", response_model=ConversationOut)
def stop_ai_conversation(
    conversation_id: int,
    payload: ConversationActionRequest = ConversationActionRequest(),
    db: Session = Depends(get_db),
) -> Conversation:
    convo = _get_convo_or_404(db, conversation_id)
    convo.ai_stopped = True
    db.commit()
    db.refresh(convo)

    log_audit(
        db,
        actor="investigator",
        action="ai_stopped",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={"actor_name": payload.actor_name, "note": payload.note or "AI automated replies halted."},
    )
    return convo


@router.post("/{conversation_id}/messages")
def post_message(
    conversation_id: int,
    payload: MessageCreate,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    convo = _get_convo_or_404(db, conversation_id)
    result = process_conversation_message(
        db=db,
        conversation=convo,
        direction=payload.direction,
        content=payload.content,
        message_id=payload.message_id,
        sender_role=payload.sender_role,
        auto_reply=payload.auto_reply,
        deliver_external=payload.deliver_external,
        attachments=payload.attachments,
        metadata=payload.metadata,
    )
    return {
        "message": MessageOut.model_validate(result["message"]),
        "ai_reply": MessageOut.model_validate(result["ai_reply"]) if result["ai_reply"] else None,
        "extracted_indicators": [IndicatorOut.model_validate(i) for i in result["extracted_indicators"]],
        "correlation_matches_count": len(result["correlation_matches"]),
        "ai_decision": result["ai_decision"],
        "findings_created": result["findings_created"],
        "conversation_status": convo.status,
    }


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def get_messages(conversation_id: int, db: Session = Depends(get_db)) -> list[Message]:
    _get_convo_or_404(db, conversation_id)
    return db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.id).all()


@router.get("/{conversation_id}/profile")
def get_conversation_profile(conversation_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    _get_convo_or_404(db, conversation_id)
    return _profiler.build_profile(db, conversation_id)

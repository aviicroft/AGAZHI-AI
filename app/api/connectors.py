"""Connector status, live verification tests, and Telegram/WhatsApp webhooks."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Case, Conversation
from app.schemas import ConnectorStatusOut
from app.security import verify_investigator_key, verify_telegram_secret, verify_whatsapp_signature
from app.services.audit_service import log_audit
from app.services.connector_registry import get_connector, list_connector_statuses
from app.services.workflow_service import process_conversation_message

router = APIRouter(tags=["Connectors & Webhooks"])


@router.get("/api/connectors/status", response_model=list[ConnectorStatusOut])
def connectors_status() -> list[dict[str, Any]]:
    return list_connector_statuses()


@router.post(
    "/api/connectors/{platform}/test",
    response_model=ConnectorStatusOut,
    dependencies=[Depends(verify_investigator_key)],
)
def test_connector(platform: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    conn = get_connector(platform)
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown connector '{platform}'.")
    st = conn.connect().to_dict()
    log_audit(db, actor="investigator", action="connector_connectivity_test", details=st)
    return st


@router.post("/api/webhooks/telegram")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not verify_telegram_secret(x_telegram_bot_api_secret_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid Telegram secret token.")

    payload = await request.json()
    conn = get_connector("telegram")
    assert conn is not None
    incoming = conn.receive_message(payload)
    if not incoming:
        return {"ok": True, "ignored": True, "reason": "No supported text message in payload or chat not allowlisted."}

    convo = (
        db.query(Conversation)
        .filter(
            Conversation.platform == "telegram",
            Conversation.account_identifier == incoming.account_identifier,
        )
        .order_by(Conversation.id.desc())
        .first()
    )
    if not convo:
        # Attach to latest case or auto-create an intake case for consenting test bot traffic
        case = db.query(Case).order_by(Case.id.desc()).first()
        if not case:
            case = Case(
                case_ref="CASE-TG-INTAKE",
                crime_category="Unclassified Intake Lead",
                background="Auto-created from incoming Telegram test webhook.",
            )
            db.add(case)
            db.commit()
            db.refresh(case)
        convo = Conversation(
            case_id=case.id,
            platform="telegram",
            account_identifier=incoming.account_identifier,
            status="PENDING_APPROVAL",
            objective="Gather verifiable details regarding the outreach.",
        )
        db.add(convo)
        db.commit()
        db.refresh(convo)

    deliver = bool(settings.telegram_bot_token)
    res = process_conversation_message(
        db=db,
        conversation=convo,
        direction="incoming",
        content=incoming.content,
        message_id=incoming.message_id,
        sender_role="suspect",
        auto_reply=(convo.status == "ACTIVE" and not convo.ai_stopped),
        deliver_external=deliver,
        attachments=incoming.attachments,
        metadata=incoming.raw_metadata,
    )
    return {
        "ok": True,
        "conversation_id": convo.id,
        "status": convo.status,
        "extracted_count": len(res["extracted_indicators"]),
        "ai_replied": bool(res["ai_reply"]),
    }


@router.get("/api/webhooks/whatsapp")
def whatsapp_webhook_verify(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return PlainTextResponse(content=hub_challenge or "")
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="WhatsApp webhook verification failed.")


@router.post("/api/webhooks/whatsapp")
async def whatsapp_webhook_receive(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    raw_body = await request.body()
    if not verify_whatsapp_signature(raw_body, x_hub_signature_256):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid X-Hub-Signature-256 header.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload.") from exc

    conn = get_connector("whatsapp")
    assert conn is not None
    incoming = conn.receive_message(payload)
    if not incoming:
        return {"ok": True, "ignored": True, "reason": "No text/interactive message in webhook payload."}

    convo = (
        db.query(Conversation)
        .filter(
            Conversation.platform == "whatsapp",
            Conversation.account_identifier == incoming.account_identifier,
        )
        .order_by(Conversation.id.desc())
        .first()
    )
    if not convo:
        case = db.query(Case).order_by(Case.id.desc()).first()
        if not case:
            case = Case(
                case_ref="CASE-WA-INTAKE",
                crime_category="Unclassified Intake Lead",
                background="Auto-created from incoming WhatsApp sandbox webhook.",
            )
            db.add(case)
            db.commit()
            db.refresh(case)
        convo = Conversation(
            case_id=case.id,
            platform="whatsapp",
            account_identifier=incoming.account_identifier,
            status="PENDING_APPROVAL",
            objective="Collect verifiable payment/entity details from consenting test account.",
        )
        db.add(convo)
        db.commit()
        db.refresh(convo)

    deliver = bool(settings.whatsapp_access_token and settings.whatsapp_phone_number_id)
    res = process_conversation_message(
        db=db,
        conversation=convo,
        direction="incoming",
        content=incoming.content,
        message_id=incoming.message_id,
        sender_role="suspect",
        auto_reply=(convo.status == "ACTIVE" and not convo.ai_stopped),
        deliver_external=deliver,
        metadata=incoming.raw_metadata,
    )
    return {
        "ok": True,
        "conversation_id": convo.id,
        "status": convo.status,
        "extracted_count": len(res["extracted_indicators"]),
        "ai_replied": bool(res["ai_reply"]),
    }

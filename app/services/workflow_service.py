"""Core message orchestration workflow connecting raw storage, agents, connectors, and audit logs."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.conversation_agent import ConversationAgent
from app.agents.correlation_agent import CorrelationAgent
from app.agents.extraction_agent import ExtractionAgent
from app.models import Approval, Conversation, Finding, Indicator, Message
from app.services.audit_service import log_audit
from app.services.connector_registry import get_connector

conversation_agent = ConversationAgent()
extraction_agent = ExtractionAgent()
correlation_agent = CorrelationAgent()


def process_conversation_message(
    db: Session,
    conversation: Conversation,
    direction: str,
    content: str,
    message_id: str | None = None,
    sender_role: str | None = None,
    auto_reply: bool = True,
    deliver_external: bool = False,
    attachments: list[dict[str, Any]] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Store immutable raw message, extract indicators, correlate, and optionally generate safe AI reply."""
    role = sender_role or ("suspect" if direction == "incoming" else "investigator")
    ext_msg_id = message_id or f"msg-{uuid.uuid4().hex[:12]}"
    meta = dict(metadata or {})

    # Optional external delivery for investigator/manual outgoing message
    delivery_status = "received" if direction == "incoming" else "sent"
    send_error: str | None = None
    if direction == "outgoing" and deliver_external:
        connector = get_connector(conversation.platform)
        if connector:
            send_res = connector.send_message(
                conversation.account_identifier,
                content,
                metadata={"website_url": conversation.website_url, **meta},
            )
            delivery_status = send_res.delivery_status
            if send_res.message_id:
                ext_msg_id = send_res.message_id
            if send_res.raw_response:
                meta["connector_response"] = send_res.raw_response
            if not send_res.ok:
                send_error = send_res.error
                conversation.last_error = send_error
                db.add(
                    Finding(
                        case_id=conversation.case_id,
                        conversation_id=conversation.id,
                        finding_type="platform_error",
                        severity="warning",
                        content=f"Outbound delivery failed on {conversation.platform}: {send_error}",
                        source_message_ids="[]",
                    )
                )

    raw_msg = Message(
        conversation_id=conversation.id,
        direction=direction,
        message_id=ext_msg_id,
        sender_role=role,
        content=content,
        delivery_status=delivery_status,
        raw_metadata=json.dumps(meta, default=str, ensure_ascii=False),
        attachments_json=json.dumps(attachments or [], default=str, ensure_ascii=False),
    )
    db.add(raw_msg)
    db.commit()
    db.refresh(raw_msg)

    actor = "investigator" if role == "investigator" else ("ai" if role == "ai" else "system")
    log_audit(
        db,
        actor=actor,
        action=f"message_{direction}",
        case_id=conversation.case_id,
        conversation_id=conversation.id,
        details={
            "message_db_id": raw_msg.id,
            "message_id": raw_msg.message_id,
            "delivery_status": delivery_status,
            "error": send_error,
        },
    )

    extracted_rows: list[Indicator] = []
    correlation_rows = []
    ai_reply_msg: Message | None = None
    ai_decision: dict[str, Any] = {}
    new_findings: list[Finding] = []

    if direction == "incoming":
        # 1. Extraction Agent linked to exact source_message_id
        extracted_items = extraction_agent.extract(content, source_message_id=raw_msg.id, use_llm=True)
        for item in extracted_items:
            exists = (
                db.query(Indicator)
                .filter(
                    Indicator.case_id == conversation.case_id,
                    Indicator.conversation_id == conversation.id,
                    Indicator.indicator_type == item["indicator_type"],
                    Indicator.normalized_value == item["normalized_value"],
                )
                .first()
            )
            if exists:
                continue
            ind = Indicator(
                case_id=conversation.case_id,
                conversation_id=conversation.id,
                indicator_type=item["indicator_type"],
                value=item["value"],
                normalized_value=item["normalized_value"],
                source_message_id=raw_msg.id,
                classification=item["classification"],
                verification_status="PENDING",
                confidence=item["confidence"],
                notes=item["notes"],
            )
            db.add(ind)
            extracted_rows.append(ind)
        db.commit()
        for ind in extracted_rows:
            db.refresh(ind)

        if extracted_rows:
            log_audit(
                db,
                actor="ai",
                action="indicators_extracted",
                case_id=conversation.case_id,
                conversation_id=conversation.id,
                details={
                    "source_message_id": raw_msg.id,
                    "count": len(extracted_rows),
                    "types": [i.indicator_type for i in extracted_rows],
                },
            )

        # 2. Correlation Agent across cases (requires investigator approval)
        correlation_rows = correlation_agent.correlate_case(db, conversation.case_id)
        if correlation_rows:
            log_audit(
                db,
                actor="ai",
                action="correlation_scan_completed",
                case_id=conversation.case_id,
                conversation_id=conversation.id,
                details={"matches_found": len(correlation_rows)},
            )

        # 3. Conversation Agent (only if conversation ACTIVE, AI not stopped, and auto_reply enabled)
        if auto_reply and conversation.status == "ACTIVE" and not conversation.ai_stopped:
            prior_msgs = (
                db.query(Message)
                .filter(Message.conversation_id == conversation.id, Message.id != raw_msg.id)
                .order_by(Message.id)
                .all()
            )
            history = [
                {"id": m.id, "direction": m.direction, "content": m.content, "sender_role": m.sender_role}
                for m in prior_msgs
            ]
            ai_decision = conversation_agent.generate_reply(history, content, conversation.objective)

            # Persist any contradictions separately from raw messages
            for contr in ai_decision.get("contradictions", []):
                f_row = Finding(
                    case_id=conversation.case_id,
                    conversation_id=conversation.id,
                    finding_type="contradiction",
                    severity=contr.get("severity", "warning"),
                    content=contr["content"],
                    source_message_ids=json.dumps([*contr.get("source_message_ids", []), raw_msg.id]),
                )
                db.add(f_row)
                new_findings.append(f_row)

            if ai_decision.get("escalated"):
                reasons = ai_decision.get("escalation_reasons", [])
                esc_finding = Finding(
                    case_id=conversation.case_id,
                    conversation_id=conversation.id,
                    finding_type="escalation",
                    severity="high",
                    content=f"Escalation triggered ({', '.join(reasons)}). AI auto-reply halted pending investigator review.",
                    source_message_ids=json.dumps([raw_msg.id]),
                )
                db.add(esc_finding)
                new_findings.append(esc_finding)

                conversation.status = "PAUSED"
                approval = Approval(
                    case_id=conversation.case_id,
                    conversation_id=conversation.id,
                    requested_by="ai",
                    action="review_escalation_and_resume",
                    notes=f"Triggers detected: {', '.join(reasons)} in message #{raw_msg.id}",
                    status="PENDING",
                )
                db.add(approval)
                db.commit()
                log_audit(
                    db,
                    actor="ai",
                    action="conversation_escalated_and_paused",
                    case_id=conversation.case_id,
                    conversation_id=conversation.id,
                    details={"triggers": reasons, "source_message_id": raw_msg.id},
                )
            else:
                reply_text = ai_decision.get("reply")
                if reply_text:
                    reply_delivery = "sent"
                    reply_meta: dict[str, Any] = {
                        "provider": ai_decision.get("provider"),
                        "reason": ai_decision.get("reason"),
                        "in_reply_to": raw_msg.id,
                    }
                    reply_ext_id = f"ai-{uuid.uuid4().hex[:12]}"

                    if deliver_external:
                        connector = get_connector(conversation.platform)
                        if connector:
                            sres = connector.send_message(
                                conversation.account_identifier,
                                reply_text,
                                metadata={"website_url": conversation.website_url},
                            )
                            reply_delivery = sres.delivery_status
                            if sres.message_id:
                                reply_ext_id = sres.message_id
                            if not sres.ok:
                                reply_meta["delivery_error"] = sres.error
                                conversation.last_error = sres.error
                                db.add(
                                    Finding(
                                        case_id=conversation.case_id,
                                        conversation_id=conversation.id,
                                        finding_type="platform_error",
                                        severity="warning",
                                        content=f"AI reply delivery failed on {conversation.platform}: {sres.error}",
                                        source_message_ids=json.dumps([raw_msg.id]),
                                    )
                                )

                    ai_reply_msg = Message(
                        conversation_id=conversation.id,
                        direction="outgoing",
                        message_id=reply_ext_id,
                        sender_role="ai",
                        content=reply_text,
                        delivery_status=reply_delivery,
                        raw_metadata=json.dumps(reply_meta, default=str, ensure_ascii=False),
                    )
                    db.add(ai_reply_msg)
                    db.commit()
                    db.refresh(ai_reply_msg)

                    log_audit(
                        db,
                        actor="ai",
                        action="ai_reply_generated",
                        case_id=conversation.case_id,
                        conversation_id=conversation.id,
                        details={
                            "reply_message_db_id": ai_reply_msg.id,
                            "provider": ai_decision.get("provider"),
                            "delivery_status": reply_delivery,
                        },
                    )
            if new_findings:
                db.commit()

    return {
        "message": raw_msg,
        "extracted_indicators": extracted_rows,
        "correlation_matches": correlation_rows,
        "ai_reply": ai_reply_msg,
        "ai_decision": ai_decision,
        "findings_created": len(new_findings),
    }

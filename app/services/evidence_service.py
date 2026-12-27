"""Evidence vault service: deterministic JSON export with SHA-256 integrity hashing."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditLog, Case, Conversation, EvidenceExport, Finding, Indicator, Message
from app.security import sanitize_filename
from app.services.audit_service import log_audit


def compute_sha256_bytes(data: bytes) -> str:
    """Compute hex SHA-256 digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def compute_sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file on disk."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_json(raw: str, fallback: Any) -> Any:
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def build_evidence_payload(db: Session, conversation_id: int) -> dict[str, Any]:
    """Assemble structured evidence package with raw messages kept strictly separate from AI outputs."""
    convo = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not convo:
        raise ValueError(f"Conversation {conversation_id} not found")
    case = db.query(Case).filter(Case.id == convo.case_id).first()
    if not case:
        raise ValueError(f"Case {convo.case_id} not found")

    messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.id).all()
    indicators = (
        db.query(Indicator)
        .filter(Indicator.conversation_id == conversation_id)
        .order_by(Indicator.id)
        .all()
    )
    findings = (
        db.query(Finding)
        .filter(Finding.conversation_id == conversation_id)
        .order_by(Finding.id)
        .all()
    )
    audits = (
        db.query(AuditLog)
        .filter(AuditLog.conversation_id == conversation_id)
        .order_by(AuditLog.id)
        .all()
    )

    raw_messages = []
    attachments = []
    failed_deliveries = []
    website_interactions = []

    for m in messages:
        meta = _safe_json(m.raw_metadata, {})
        atts = _safe_json(m.attachments_json, [])
        raw_messages.append(
            {
                "db_id": m.id,
                "message_id": m.message_id,
                "direction": m.direction,
                "sender_role": m.sender_role,
                "content": m.content,
                "delivery_status": m.delivery_status,
                "timestamp": m.timestamp.isoformat(),
                "raw_metadata": meta,
            }
        )
        if atts:
            attachments.append({"source_message_id": m.id, "message_id": m.message_id, "items": atts})
        if m.delivery_status in {"failed", "blocked", "pending_approval"}:
            failed_deliveries.append(
                {
                    "source_message_id": m.id,
                    "message_id": m.message_id,
                    "delivery_status": m.delivery_status,
                    "timestamp": m.timestamp.isoformat(),
                    "metadata": meta,
                }
            )
        if convo.platform == "ecommerce" or meta.get("page_url"):
            website_interactions.append(
                {
                    "source_message_id": m.id,
                    "page_url": meta.get("page_url") or convo.website_url or convo.account_identifier,
                    "direction": m.direction,
                    "timestamp": m.timestamp.isoformat(),
                    "selectors": {
                        "input": meta.get("input_selector"),
                        "submit": meta.get("submit_selector"),
                        "reply": meta.get("reply_selector"),
                    },
                }
            )

    ai_actions = [
        {
            "id": a.id,
            "action": a.action,
            "details": _safe_json(a.details, a.details),
            "timestamp": a.timestamp.isoformat(),
        }
        for a in audits
        if a.actor == "ai"
    ]
    investigator_interventions = [
        {
            "id": a.id,
            "action": a.action,
            "details": _safe_json(a.details, a.details),
            "timestamp": a.timestamp.isoformat(),
        }
        for a in audits
        if a.actor == "investigator"
    ]
    platform_errors = [
        {
            "id": f.id,
            "severity": f.severity,
            "content": f.content,
            "timestamp": f.created_at.isoformat(),
        }
        for f in findings
        if f.finding_type == "platform_error"
    ]

    return {
        "schema_version": "1.0",
        "disclaimer": (
            "Original raw conversation records are stored separately from AI-generated findings. "
            "AI indicators and inferences represent investigative leads, not conclusive identity."
        ),
        "export_time_utc": datetime.now(timezone.utc).isoformat(),
        "case_ref": case.case_ref,
        "crime_category": case.crime_category,
        "conversation_id": convo.id,
        "platform": convo.platform,
        "account_identifier": convo.account_identifier,
        "conversation_status": convo.status,
        "website_url": convo.website_url,
        # Strictly separated raw evidence:
        "raw_messages": raw_messages,
        "attachments": attachments,
        "website_interactions": website_interactions,
        "failed_deliveries": failed_deliveries,
        "platform_errors": platform_errors,
        # Strictly separated AI & investigative outputs:
        "ai_outputs_separate": {
            "extracted_indicators": [
                {
                    "id": i.id,
                    "indicator_type": i.indicator_type,
                    "value": i.value,
                    "normalized_value": i.normalized_value,
                    "source_message_id": i.source_message_id,
                    "classification": i.classification,
                    "verification_status": i.verification_status,
                    "confidence": i.confidence,
                }
                for i in indicators
            ],
            "ai_findings": [
                {
                    "id": f.id,
                    "finding_type": f.finding_type,
                    "severity": f.severity,
                    "content": f.content,
                    "source_message_ids": _safe_json(f.source_message_ids, []),
                    "timestamp": f.created_at.isoformat(),
                }
                for f in findings
                if f.finding_type != "platform_error"
            ],
        },
        "ai_actions": ai_actions,
        "investigator_interventions": investigator_interventions,
    }


def export_conversation_evidence(
    db: Session,
    conversation_id: int,
    exported_by: str = "investigator",
) -> EvidenceExport:
    """Write evidence JSON to disk, compute SHA-256, persist EvidenceExport, and audit-log."""
    settings.ensure_dirs()
    payload = build_evidence_payload(db, conversation_id)
    convo = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_name = sanitize_filename(f"evidence_{payload['case_ref']}_conv{conversation_id}_{ts_tag}.json")
    file_path = settings.evidence_dir / file_name

    serialized = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
    file_path.write_bytes(serialized)
    sha256_hash = compute_sha256_bytes(serialized)

    export_row = EvidenceExport(
        case_id=convo.case_id,
        conversation_id=convo.id,
        file_name=file_name,
        file_path=str(file_path),
        sha256_hash=sha256_hash,
        file_size_bytes=len(serialized),
        exported_by=exported_by,
    )
    db.add(export_row)
    db.commit()
    db.refresh(export_row)

    log_audit(
        db,
        actor="investigator",
        action="evidence_exported",
        case_id=convo.case_id,
        conversation_id=convo.id,
        details={
            "export_id": export_row.id,
            "file_name": file_name,
            "sha256_hash": sha256_hash,
            "file_size_bytes": len(serialized),
        },
    )
    return export_row

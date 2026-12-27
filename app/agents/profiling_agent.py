"""Profiling Agent: builds evidence-linked investigative intelligence profiles."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.models import Case, Conversation, CorrelationMatch, Finding, Indicator, Message


class ProfilingAgent:
    """Builds a structured, evidence-linked profile per conversation (never conclusive identity)."""

    def build_profile(self, db: Session, conversation_id: int) -> dict[str, Any]:
        convo = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not convo:
            raise ValueError(f"Conversation {conversation_id} not found")

        case = db.query(Case).filter(Case.id == convo.case_id).first()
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
        correlations = (
            db.query(CorrelationMatch)
            .filter(
                (CorrelationMatch.source_case_id == convo.case_id)
                | (CorrelationMatch.target_case_id == convo.case_id)
            )
            .all()
        )

        incoming_count = sum(1 for m in messages if m.direction == "incoming")
        outgoing_count = sum(1 for m in messages if m.direction == "outgoing")
        failed_count = sum(1 for m in messages if m.delivery_status == "failed")

        cls_counts = Counter(ind.classification for ind in indicators)
        ver_counts = Counter(ind.verification_status for ind in indicators)
        type_counts = Counter(ind.indicator_type for ind in indicators)

        contradictions = [
            {
                "id": f.id,
                "severity": f.severity,
                "content": f.content,
                "source_message_ids": _safe_json_loads(f.source_message_ids, []),
                "created_at": f.created_at.isoformat(),
            }
            for f in findings
            if f.finding_type == "contradiction"
        ]
        escalations = [
            {
                "id": f.id,
                "severity": f.severity,
                "content": f.content,
                "source_message_ids": _safe_json_loads(f.source_message_ids, []),
                "created_at": f.created_at.isoformat(),
            }
            for f in findings
            if f.finding_type == "escalation"
        ]

        unresolved_questions = self._compute_unresolved_questions(type_counts, contradictions, escalations, messages)
        suggested_classification = self._suggest_fraud_classification(case, messages, type_counts, escalations)

        return {
            "disclaimer": (
                "INVESTIGATIVE INTELLIGENCE ONLY: AI-generated profile and account associations are "
                "leads requiring human verification, not conclusive proof of identity."
            ),
            "case_ref": case.case_ref if case else None,
            "conversation_id": convo.id,
            "platform": convo.platform,
            "account_identifier": convo.account_identifier,
            "conversation_status": convo.status,
            "objective": convo.objective,
            "message_stats": {
                "total": len(messages),
                "incoming": incoming_count,
                "outgoing": outgoing_count,
                "failed_deliveries": failed_count,
            },
            "indicator_summary": {
                "total": len(indicators),
                "by_type": dict(type_counts),
                "by_classification": dict(cls_counts),
                "by_verification_status": dict(ver_counts),
            },
            "evidence_linked_indicators": [
                {
                    "id": ind.id,
                    "type": ind.indicator_type,
                    "value": ind.value,
                    "source_message_id": ind.source_message_id,
                    "classification": ind.classification,
                    "verification_status": ind.verification_status,
                    "confidence": ind.confidence,
                }
                for ind in indicators
            ],
            "contradictions": contradictions,
            "escalations": escalations,
            "unresolved_questions": unresolved_questions,
            "cross_case_leads_count": len(correlations),
            "pending_cross_case_leads": sum(1 for c in correlations if c.status == "PENDING"),
            "suggested_fraud_classification": suggested_classification,
        }

    def _compute_unresolved_questions(
        self,
        type_counts: Counter[str],
        contradictions: list[dict[str, Any]],
        escalations: list[dict[str, Any]],
        messages: list[Message],
    ) -> list[str]:
        questions: list[str] = []
        if type_counts["upi"] > 0:
            questions.append("Verify registered beneficiary name and bank nodal details for captured UPI handle(s).")
        if type_counts["wallet"] > 0:
            questions.append("Check blockchain explorer attribution for wallet address(es) via lawful request.")
        if type_counts["url"] > 0:
            questions.append("Inspect WHOIS/registrar records and hosting ASN for shared URL(s).")
        if type_counts["phone"] == 0:
            questions.append("No phone number observed yet; confirm alternate callback contact if lawfully needed.")
        if type_counts["email"] == 0:
            questions.append("No official support email obtained yet.")
        if contradictions:
            questions.append("Resolve factual contradictions logged between suspect statements before escalation.")
        if escalations:
            questions.append("Investigator decision required on flagged OTP/credential/payment-urgency escalation.")
        if len(messages) < 3:
            questions.append("Limited conversation depth; more interaction may clarify operational pattern.")
        return questions

    def _suggest_fraud_classification(
        self,
        case: Case | None,
        messages: list[Message],
        type_counts: Counter[str],
        escalations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        corpus = " ".join(m.content.lower() for m in messages if m.direction == "incoming")
        if any(w in corpus for w in ("otp", "cvv", "password", "pin")):
            label = "Credential / OTP Phishing (Suspected)"
        elif any(w in corpus for w in ("task", "commission", "telegram", "part-time", "job")):
            label = "Task / Job Scam (Suspected)"
        elif any(w in corpus for w in ("parcel", "customs", "courier", "delivery", "order")):
            label = "E-Commerce / Courier Advance-Fee Scam (Suspected)"
        elif type_counts["wallet"] > 0 or any(w in corpus for w in ("crypto", "usdt", "trading", "double", "profit", "invest")):
            label = "Investment / Crypto Fraud (Suspected)"
        elif case and case.crime_category:
            label = f"{case.crime_category} (Case Intake Category)"
        else:
            label = "Unclassified Financial Fraud Lead"

        return {
            "label": label,
            "basis": (
                f"{sum(type_counts.values())} extracted indicator(s), {len(escalations)} escalation trigger(s), "
                "rule-based lead classification requiring investigator sign-off."
            ),
            "conclusive": False,
        }


def _safe_json_loads(raw: str, default: Any) -> Any:
    try:
        return json.loads(raw)
    except Exception:
        return default

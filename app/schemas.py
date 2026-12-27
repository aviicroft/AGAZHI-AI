"""Pydantic request and response schemas for AGAZHI AI."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

PlatformType = Literal["telegram", "whatsapp", "messenger", "instagram", "x", "ecommerce"]
ConversationStatus = Literal["PENDING_APPROVAL", "ACTIVE", "PAUSED", "COMPLETED", "FAILED"]
IndicatorType = Literal["phone", "upi", "email", "url", "wallet", "alias", "location"]
ClassificationType = Literal["observed", "claim", "inference"]
VerificationStatus = Literal["PENDING", "ACCEPTED", "REJECTED"]
ApprovalDecision = Literal["APPROVED", "REJECTED"]


class CaseCreate(BaseModel):
    case_ref: str = Field(..., min_length=3, max_length=64, examples=["CASE-2026-001"])
    crime_category: str = Field(..., min_length=2, max_length=120, examples=["Investment / UPI Fraud"])
    background: str = Field(default="", max_length=4000)


class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_ref: str
    crime_category: str
    background: str
    created_at: datetime


class ConversationCreate(BaseModel):
    case_id: int
    platform: PlatformType
    account_identifier: str = Field(..., min_length=1, max_length=255)
    objective: str = Field(..., min_length=3, max_length=2000)
    website_url: str | None = Field(default=None, max_length=1024)
    requested_by: str = Field(default="investigator", max_length=64)


class ConversationActionRequest(BaseModel):
    actor_name: str = Field(default="investigator", max_length=120)
    note: str = Field(default="", max_length=1000)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    platform: str
    account_identifier: str
    status: str
    objective: str
    website_url: str | None = None
    ai_stopped: bool
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    direction: Literal["incoming", "outgoing"] = "incoming"
    content: str = Field(..., min_length=1, max_length=5000)
    message_id: str | None = Field(default=None, max_length=128)
    sender_role: Literal["suspect", "ai", "investigator", "system"] | None = None
    auto_reply: bool = True
    deliver_external: bool = False
    attachments: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    direction: str
    message_id: str
    sender_role: str
    content: str
    delivery_status: str
    raw_metadata: str
    attachments_json: str
    timestamp: datetime


class IndicatorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    conversation_id: int | None = None
    indicator_type: str
    value: str
    normalized_value: str
    source_message_id: int | None = None
    classification: str
    verification_status: str
    confidence: float
    notes: str
    created_at: datetime


class IndicatorUpdate(BaseModel):
    verification_status: VerificationStatus | None = None
    classification: ClassificationType | None = None
    notes: str | None = Field(default=None, max_length=1000)
    actor_name: str = Field(default="investigator", max_length=120)


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int | None = None
    conversation_id: int
    requested_by: str
    action: str
    notes: str
    status: str
    decided_by: str | None = None
    decision_note: str | None = None
    created_at: datetime
    decided_at: datetime | None = None


class ApprovalDecisionRequest(BaseModel):
    decision: ApprovalDecision
    decided_by: str = Field(default="investigator", max_length=120)
    note: str = Field(default="", max_length=1000)


class CorrelationMatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_case_id: int
    target_case_id: int
    source_indicator_id: int | None = None
    target_indicator_id: int | None = None
    indicator_type: str
    source_value: str
    target_value: str
    match_type: str
    similarity_reason: str
    status: str
    reviewed_by: str | None = None
    decision_note: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None


class CorrelationDecisionRequest(BaseModel):
    decision: ApprovalDecision
    reviewed_by: str = Field(default="investigator", max_length=120)
    note: str = Field(default="", max_length=1000)


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int | None = None
    conversation_id: int | None = None
    actor: str
    action: str
    details: str
    timestamp: datetime


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    conversation_id: int | None = None
    finding_type: str
    severity: str
    content: str
    source_message_ids: str
    created_at: datetime


class EvidenceExportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    conversation_id: int
    file_name: str
    file_path: str
    sha256_hash: str
    file_size_bytes: int
    exported_by: str
    exported_at: datetime


class ConnectorStatusOut(BaseModel):
    platform: str
    status: Literal["CONNECTED", "RESTRICTED", "PENDING_APPROVAL", "ERROR"]
    live_verified: bool
    mode: str
    reason: str
    required_credentials: list[str]
    missing_credentials: list[str]
    last_checked: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)

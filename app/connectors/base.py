"""Abstract base class for all AGAZHI AI platform connectors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ConnectorStatus:
    platform: str
    status: str  # CONNECTED | RESTRICTED | PENDING_APPROVAL | ERROR
    live_verified: bool
    mode: str
    reason: str
    required_credentials: list[str] = field(default_factory=list)
    missing_credentials: list[str] = field(default_factory=list)
    last_checked: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "status": self.status,
            "live_verified": self.live_verified,
            "mode": self.mode,
            "reason": self.reason,
            "required_credentials": self.required_credentials,
            "missing_credentials": self.missing_credentials,
            "last_checked": self.last_checked,
            "details": self.details,
        }


@dataclass
class NormalizedIncomingMessage:
    platform: str
    account_identifier: str
    message_id: str
    content: str
    timestamp: str
    raw_metadata: dict[str, Any] = field(default_factory=dict)
    attachments: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class SendResult:
    ok: bool
    delivery_status: str  # sent | failed | blocked | pending_approval
    message_id: str | None = None
    error: str | None = None
    raw_response: dict[str, Any] = field(default_factory=dict)


class BaseConnector(ABC):
    """Unified interface for messaging and authorized e-commerce connectors."""

    platform: str = "base"

    @abstractmethod
    def connect(self) -> ConnectorStatus:
        """Validate credentials and probe live API connectivity when configured."""

    @abstractmethod
    def receive_message(self, payload: dict[str, Any]) -> NormalizedIncomingMessage | None:
        """Normalize an incoming webhook/DOM payload into a standard message object."""

    @abstractmethod
    def send_message(
        self,
        recipient: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> SendResult:
        """Send an outbound message using the platform's official API/mechanism."""

    @abstractmethod
    def get_status(self) -> ConnectorStatus:
        """Return honest connector status without claiming live connectivity unless verified."""

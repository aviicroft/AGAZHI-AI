"""X (Twitter) Direct Messages connector (honest PENDING_APPROVAL until API access approved)."""

from __future__ import annotations

from typing import Any

from app.config import settings
from app.connectors.base import (
    BaseConnector,
    ConnectorStatus,
    NormalizedIncomingMessage,
    SendResult,
    utcnow_iso,
)


class XConnector(BaseConnector):
    platform = "x"

    def __init__(self) -> None:
        self._last_checked: str | None = None

    def _missing_creds(self) -> list[str]:
        missing: list[str] = []
        if not settings.x_bearer_token:
            missing.append("X_BEARER_TOKEN")
        if not settings.x_access_token:
            missing.append("X_ACCESS_TOKEN")
        if not settings.x_dm_access_approved:
            missing.append("X_DM_ACCESS_APPROVED=true")
        return missing

    def connect(self) -> ConnectorStatus:
        self._last_checked = utcnow_iso()
        return self.get_status()

    def receive_message(self, payload: dict[str, Any]) -> NormalizedIncomingMessage | None:
        events = payload.get("direct_message_events") or []
        if not events:
            return None
        ev = events[0]
        msg_create = ev.get("message_create") or {}
        sender_id = str(msg_create.get("sender_id", "")).strip()
        text = str((msg_create.get("message_data") or {}).get("text", "")).strip()
        if not sender_id or not text:
            return None
        return NormalizedIncomingMessage(
            platform=self.platform,
            account_identifier=sender_id,
            message_id=str(ev.get("id", f"x-{utcnow_iso()}")),
            content=text,
            timestamp=utcnow_iso(),
            raw_metadata={"event_type": ev.get("type")},
        )

    def send_message(
        self,
        recipient: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> SendResult:
        missing = self._missing_creds()
        if missing:
            return SendResult(
                ok=False,
                delivery_status="pending_approval",
                error=f"X API DM permissions missing: {', '.join(missing)}",
            )
        return SendResult(
            ok=False,
            delivery_status="pending_approval",
            error="X DM send requires verified elevated developer tier and OAuth user-context test.",
        )

    def get_status(self) -> ConnectorStatus:
        missing = self._missing_creds()
        required = ["X_BEARER_TOKEN", "X_ACCESS_TOKEN", "X_DM_ACCESS_APPROVED=true"]
        return ConnectorStatus(
            platform=self.platform,
            status="PENDING_APPROVAL" if missing else "RESTRICTED",
            live_verified=False,
            mode="x_api_v2_pending",
            reason=(
                "X DM API requires approved developer tier with Direct Message read/write scopes."
                if missing
                else "Credentials present; live DM endpoint verification required before claiming CONNECTED."
            ),
            required_credentials=required,
            missing_credentials=missing,
            last_checked=self._last_checked,
        )

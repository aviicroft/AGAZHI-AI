"""Instagram Messaging API connector (honest PENDING_APPROVAL until Meta App Review)."""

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


class InstagramConnector(BaseConnector):
    platform = "instagram"

    def __init__(self) -> None:
        self._last_checked: str | None = None

    def _missing_creds(self) -> list[str]:
        missing: list[str] = []
        if not settings.instagram_access_token:
            missing.append("INSTAGRAM_ACCESS_TOKEN")
        if not settings.instagram_app_review_approved:
            missing.append("INSTAGRAM_APP_REVIEW_APPROVED=true")
        return missing

    def connect(self) -> ConnectorStatus:
        self._last_checked = utcnow_iso()
        return self.get_status()

    def receive_message(self, payload: dict[str, Any]) -> NormalizedIncomingMessage | None:
        try:
            entry = (payload.get("entry") or [{}])[0]
            event = (entry.get("messaging") or [{}])[0]
            sender_id = str((event.get("sender") or {}).get("id", "")).strip()
            msg = event.get("message") or {}
            text = str(msg.get("text", "")).strip()
            if not sender_id or not text:
                return None
            return NormalizedIncomingMessage(
                platform=self.platform,
                account_identifier=sender_id,
                message_id=str(msg.get("mid", f"ig-{utcnow_iso()}")),
                content=text,
                timestamp=utcnow_iso(),
                raw_metadata={"ig_business_id": entry.get("id")},
            )
        except Exception:
            return None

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
                error=f"Instagram requires Meta App Review and credentials: {', '.join(missing)}",
            )
        return SendResult(
            ok=False,
            delivery_status="pending_approval",
            error="Instagram live send requires verified instagram_manage_messages permission.",
        )

    def get_status(self) -> ConnectorStatus:
        missing = self._missing_creds()
        required = ["INSTAGRAM_ACCESS_TOKEN", "INSTAGRAM_APP_REVIEW_APPROVED=true"]
        return ConnectorStatus(
            platform=self.platform,
            status="PENDING_APPROVAL" if missing else "RESTRICTED",
            live_verified=False,
            mode="instagram_graph_pending",
            reason=(
                "Instagram Messaging API requires Meta App Review (instagram_manage_messages) and connected IG Business account."
                if missing
                else "Flag set; run live Meta verification test before claiming CONNECTED."
            ),
            required_credentials=required,
            missing_credentials=missing,
            last_checked=self._last_checked,
        )

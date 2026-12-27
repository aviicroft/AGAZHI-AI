"""WhatsApp Cloud API connector (Meta Graph API v19.0)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from app.config import settings
from app.connectors.base import (
    BaseConnector,
    ConnectorStatus,
    NormalizedIncomingMessage,
    SendResult,
    utcnow_iso,
)


class WhatsAppConnector(BaseConnector):
    platform = "whatsapp"

    def __init__(self) -> None:
        self._verified = False
        self._last_error: str | None = None
        self._last_checked: str | None = None
        self._display_phone: str | None = None

    @property
    def _graph_base(self) -> str:
        return f"https://graph.facebook.com/{settings.whatsapp_graph_version}/{settings.whatsapp_phone_number_id}"

    def _missing_creds(self) -> list[str]:
        missing: list[str] = []
        if not settings.whatsapp_access_token:
            missing.append("WHATSAPP_ACCESS_TOKEN")
        if not settings.whatsapp_phone_number_id:
            missing.append("WHATSAPP_PHONE_NUMBER_ID")
        return missing

    def connect(self) -> ConnectorStatus:
        missing = self._missing_creds()
        self._last_checked = utcnow_iso()
        if missing:
            self._verified = False
            self._last_error = None
            return self.get_status()

        try:
            headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(f"{self._graph_base}?fields=display_phone_number,verified_name", headers=headers)
                data = resp.json()
                if resp.status_code == 200 and "id" in data:
                    self._verified = True
                    self._last_error = None
                    self._display_phone = data.get("display_phone_number")
                else:
                    self._verified = False
                    self._last_error = (data.get("error") or {}).get("message", f"HTTP {resp.status_code}")
        except Exception as exc:
            self._verified = False
            self._last_error = f"WhatsApp Graph API probe failed: {type(exc).__name__}: {exc}"

        return self.get_status()

    def receive_message(self, payload: dict[str, Any]) -> NormalizedIncomingMessage | None:
        try:
            entries = payload.get("entry") or []
            for entry in entries:
                for change in entry.get("changes") or []:
                    value = change.get("value") or {}
                    messages = value.get("messages") or []
                    if not messages:
                        continue
                    msg = messages[0]
                    sender = str(msg.get("from", "")).strip()
                    text_body = (msg.get("text") or {}).get("body") or ""
                    if not text_body and msg.get("type") == "interactive":
                        interactive = msg.get("interactive") or {}
                        text_body = (
                            (interactive.get("button_reply") or {}).get("title")
                            or (interactive.get("list_reply") or {}).get("title")
                            or ""
                        )
                    if not sender or not text_body:
                        continue
                    ts_unix = msg.get("timestamp")
                    ts_iso = (
                        datetime.fromtimestamp(int(ts_unix), tz=timezone.utc).isoformat()
                        if ts_unix and str(ts_unix).isdigit()
                        else utcnow_iso()
                    )
                    return NormalizedIncomingMessage(
                        platform=self.platform,
                        account_identifier=sender,
                        message_id=str(msg.get("id", f"wa-{utcnow_iso()}")),
                        content=text_body.strip(),
                        timestamp=ts_iso,
                        raw_metadata={
                            "phone_number_id": (value.get("metadata") or {}).get("phone_number_id"),
                            "msg_type": msg.get("type"),
                        },
                    )
        except Exception:
            return None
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
                error=f"WhatsApp credentials missing: {', '.join(missing)}",
            )

        headers = {
            "Authorization": f"Bearer {settings.whatsapp_access_token}",
            "Content-Type": "application/json",
        }
        body = {
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "text",
            "text": {"preview_url": False, "body": content},
        }
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(f"{self._graph_base}/messages", headers=headers, json=body)
                data = resp.json()
                if resp.status_code in (200, 201) and data.get("messages"):
                    self._verified = True
                    self._last_error = None
                    sent_id = str(data["messages"][0].get("id", ""))
                    return SendResult(ok=True, delivery_status="sent", message_id=sent_id, raw_response=data)
                err = (data.get("error") or {}).get("message", f"HTTP {resp.status_code}")
                self._last_error = err
                return SendResult(ok=False, delivery_status="failed", error=err, raw_response=data)
        except Exception as exc:
            err = f"WhatsApp send failed: {type(exc).__name__}: {exc}"
            self._last_error = err
            return SendResult(ok=False, delivery_status="failed", error=err)

    def get_status(self) -> ConnectorStatus:
        missing = self._missing_creds()
        required = ["WHATSAPP_ACCESS_TOKEN", "WHATSAPP_PHONE_NUMBER_ID"]
        if missing:
            return ConnectorStatus(
                platform=self.platform,
                status="PENDING_APPROVAL",
                live_verified=False,
                mode="sandbox_unconfigured" if settings.whatsapp_sandbox_mode else "not_configured",
                reason="Missing Meta WhatsApp Cloud API v19.0 credentials.",
                required_credentials=required,
                missing_credentials=missing,
                last_checked=self._last_checked,
            )
        if self._last_error:
            return ConnectorStatus(
                platform=self.platform,
                status="ERROR",
                live_verified=False,
                mode="graph_api_v19.0",
                reason=self._last_error,
                required_credentials=required,
                missing_credentials=[],
                last_checked=self._last_checked,
            )
        if self._verified:
            if settings.whatsapp_sandbox_mode:
                return ConnectorStatus(
                    platform=self.platform,
                    status="RESTRICTED",
                    live_verified=True,
                    mode="sandbox_graph_v19.0",
                    reason="WhatsApp Cloud API verified in SANDBOX mode (allowlisted test numbers only).",
                    required_credentials=required,
                    missing_credentials=[],
                    last_checked=self._last_checked,
                    details={"display_phone_number": self._display_phone},
                )
            return ConnectorStatus(
                platform=self.platform,
                status="CONNECTED",
                live_verified=True,
                mode="graph_api_v19.0",
                reason="WhatsApp Cloud API v19.0 verified.",
                required_credentials=required,
                missing_credentials=[],
                last_checked=self._last_checked,
                details={"display_phone_number": self._display_phone},
            )
        return ConnectorStatus(
            platform=self.platform,
            status="PENDING_APPROVAL",
            live_verified=False,
            mode="graph_api_unverified",
            reason="Credentials present but live Graph API probe has not succeeded yet. Run connector test.",
            required_credentials=required,
            missing_credentials=[],
            last_checked=self._last_checked,
        )

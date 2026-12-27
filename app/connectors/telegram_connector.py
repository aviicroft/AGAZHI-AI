"""Telegram Bot API connector (official sendMessage + webhook receive)."""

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


class TelegramConnector(BaseConnector):
    platform = "telegram"

    def __init__(self) -> None:
        self._verified = False
        self._last_error: str | None = None
        self._last_checked: str | None = None
        self._bot_username: str | None = None

    @property
    def _api_base(self) -> str:
        return f"https://api.telegram.org/bot{settings.telegram_bot_token}"

    def _missing_creds(self) -> list[str]:
        missing: list[str] = []
        if not settings.telegram_bot_token:
            missing.append("TELEGRAM_BOT_TOKEN")
        return missing

    def connect(self) -> ConnectorStatus:
        missing = self._missing_creds()
        self._last_checked = utcnow_iso()
        if missing:
            self._verified = False
            self._last_error = None
            return self.get_status()

        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(f"{self._api_base}/getMe")
                data = resp.json()
                if resp.status_code == 200 and data.get("ok"):
                    self._verified = True
                    self._last_error = None
                    self._bot_username = data.get("result", {}).get("username")
                else:
                    self._verified = False
                    self._last_error = data.get("description", f"HTTP {resp.status_code}")
        except Exception as exc:
            self._verified = False
            self._last_error = f"Telegram getMe failed: {type(exc).__name__}: {exc}"

        return self.get_status()

    def receive_message(self, payload: dict[str, Any]) -> NormalizedIncomingMessage | None:
        msg = payload.get("message") or payload.get("edited_message")
        if not isinstance(msg, dict):
            return None
        chat = msg.get("chat") or {}
        chat_id = str(chat.get("id", "")).strip()
        text = (msg.get("text") or msg.get("caption") or "").strip()
        if not chat_id or not text:
            return None

        if settings.telegram_allowed_chat_ids and chat_id not in settings.telegram_allowed_chat_ids:
            return None

        ts_unix = msg.get("date")
        ts_iso = (
            datetime.fromtimestamp(int(ts_unix), tz=timezone.utc).isoformat()
            if isinstance(ts_unix, (int, float))
            else utcnow_iso()
        )
        attachments: list[dict[str, Any]] = []
        if msg.get("photo"):
            attachments.append({"type": "photo", "count": len(msg["photo"])})
        if msg.get("document"):
            doc = msg["document"]
            attachments.append({"type": "document", "file_name": doc.get("file_name"), "mime_type": doc.get("mime_type")})

        return NormalizedIncomingMessage(
            platform=self.platform,
            account_identifier=chat_id,
            message_id=str(msg.get("message_id", f"tg-{utcnow_iso()}")),
            content=text,
            timestamp=ts_iso,
            raw_metadata={
                "update_id": payload.get("update_id"),
                "from_username": (msg.get("from") or {}).get("username"),
                "chat_type": chat.get("type"),
            },
            attachments=attachments,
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
                error=f"Telegram credentials missing: {', '.join(missing)}",
            )

        if settings.telegram_allowed_chat_ids and str(recipient) not in settings.telegram_allowed_chat_ids:
            return SendResult(
                ok=False,
                delivery_status="blocked",
                error=f"Chat ID '{recipient}' is not in TELEGRAM_ALLOWED_CHAT_IDS allowlist.",
            )

        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(
                    f"{self._api_base}/sendMessage",
                    json={"chat_id": recipient, "text": content},
                )
                data = resp.json()
                if resp.status_code == 200 and data.get("ok"):
                    self._verified = True
                    self._last_error = None
                    sent_id = str(data.get("result", {}).get("message_id", ""))
                    return SendResult(ok=True, delivery_status="sent", message_id=sent_id, raw_response=data)
                err = data.get("description", f"HTTP {resp.status_code}")
                self._last_error = err
                return SendResult(ok=False, delivery_status="failed", error=err, raw_response=data)
        except Exception as exc:
            err = f"Telegram sendMessage error: {type(exc).__name__}: {exc}"
            self._last_error = err
            return SendResult(ok=False, delivery_status="failed", error=err)

    def get_status(self) -> ConnectorStatus:
        missing = self._missing_creds()
        required = ["TELEGRAM_BOT_TOKEN"]
        if missing:
            return ConnectorStatus(
                platform=self.platform,
                status="PENDING_APPROVAL",
                live_verified=False,
                mode="not_configured",
                reason="Missing TELEGRAM_BOT_TOKEN. Configure a consenting test bot via @BotFather and run Test.",
                required_credentials=required,
                missing_credentials=missing,
                last_checked=self._last_checked,
            )
        if self._last_error:
            return ConnectorStatus(
                platform=self.platform,
                status="ERROR",
                live_verified=False,
                mode="bot_api",
                reason=self._last_error,
                required_credentials=required,
                missing_credentials=[],
                last_checked=self._last_checked,
            )
        if self._verified:
            return ConnectorStatus(
                platform=self.platform,
                status="CONNECTED",
                live_verified=True,
                mode="bot_api",
                reason=f"Telegram Bot API verified (@{self._bot_username or 'bot'}).",
                required_credentials=required,
                missing_credentials=[],
                last_checked=self._last_checked,
                details={"bot_username": self._bot_username},
            )
        return ConnectorStatus(
            platform=self.platform,
            status="PENDING_APPROVAL",
            live_verified=False,
            mode="bot_api_unverified",
            reason="Token present but live connectivity not yet verified. Run connector test.",
            required_credentials=required,
            missing_credentials=[],
            last_checked=self._last_checked,
        )

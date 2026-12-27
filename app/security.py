"""Security, safety guardrails, and webhook verification helpers."""

from __future__ import annotations

import hashlib
import hmac
import re
from pathlib import Path
from typing import Tuple

from fastapi import Header, HTTPException, status

from app.config import settings

# Patterns that must never appear in AI-generated outbound messages.
FORBIDDEN_OUTBOUND_PATTERNS = [
    re.compile(r"\b(send|share|give|tell)\s+(me\s+)?(your\s+)?(otp|one[\s-]?time\s+password|password|pin|cvv|mpin)\b", re.I),
    re.compile(r"\b(transfer|send|wire)\s+(money|funds|crypto|usdt|btc|rs\.?|inr)\b", re.I),
    re.compile(r"\b(click\s+this\s+apk|install\s+anydesk|teamviewer|malware|ransomware|phish)\b", re.I),
]

# Escalation triggers in incoming suspect messages.
ESCALATION_PATTERNS = [
    ("otp_request", re.compile(r"\b(otp|one[\s-]?time\s+password|verification\s+code)\b", re.I)),
    ("credential_request", re.compile(r"\b(password|passcode|pin|mpin|login\s+credentials)\b", re.I)),
    ("card_cvv_request", re.compile(r"\b(cvv|cvc|card\s+number|atm\s+pin|expiry\s+date)\b", re.I)),
    ("threat_or_coercion", re.compile(r"\b(arrest|warrant|police\s+case\s+against\s+you|kill|leak\s+your\s+photos|blackmail|threat|legal\s+action\s+now)\b", re.I)),
    ("urgent_payment", re.compile(r"\b(send\s+money\s+now|pay\s+immediately|transfer\s+now|urgent\s+payment|last\s+chance\s+to\s+pay|freeze\s+your\s+account)\b", re.I)),
]


def check_outbound_safety(text: str) -> Tuple[bool, str | None]:
    """Ensure AI-generated outbound content obeys safety policy."""
    for pattern in FORBIDDEN_OUTBOUND_PATTERNS:
        if pattern.search(text):
            return False, f"Blocked by outbound safety policy matching pattern: {pattern.pattern}"
    return True, None


def detect_escalation_triggers(text: str) -> list[str]:
    """Detect escalation categories inside an incoming message."""
    hits: list[str] = []
    for label, pattern in ESCALATION_PATTERNS:
        if pattern.search(text):
            hits.append(label)
    return hits


def verify_whatsapp_signature(raw_body: bytes, signature_header: str | None) -> bool:
    """Verify Meta X-Hub-Signature-256 HMAC when WHATSAPP_APP_SECRET is configured."""
    secret = settings.whatsapp_app_secret
    if not secret:
        return True  # No secret configured; caller must rely on sandbox/local controls.
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def verify_telegram_secret(secret_header: str | None) -> bool:
    """Verify Telegram X-Telegram-Bot-Api-Secret-Token when configured."""
    expected = settings.telegram_webhook_secret
    if not expected:
        return True
    if not secret_header:
        return False
    return hmac.compare_digest(expected, secret_header.strip())


def verify_investigator_key(x_api_key: str | None = Header(default=None)) -> None:
    """Optional API key guard for investigator endpoints when INVESTIGATOR_API_KEY is set."""
    if not settings.investigator_api_key:
        return
    if not x_api_key or not hmac.compare_digest(settings.investigator_api_key, x_api_key.strip()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header.",
        )


def resolve_safe_storage_path(requested_path: str) -> Path:
    """Prevent path traversal; allow downloads only from evidence/reports directories."""
    candidate = Path(requested_path).resolve()
    allowed_roots = [settings.evidence_dir.resolve(), settings.reports_dir.resolve()]
    for root in allowed_roots:
        try:
            candidate.relative_to(root)
            if candidate.exists() and candidate.is_file():
                return candidate
        except ValueError:
            continue
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Requested file not found or not permitted.")


def sanitize_filename(value: str) -> str:
    """Sanitize a string for safe filesystem usage."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_") or "export"


def is_approved_ecommerce_url(url: str) -> bool:
    """Enforce that Playwright interacts strictly with configured authorized URLs."""
    cleaned = url.strip().rstrip("/")
    for allowed in settings.ecommerce_approved_urls:
        base = allowed.strip().rstrip("/")
        if cleaned == base or cleaned.startswith(base + "/") or cleaned.startswith(base + "?"):
            return True
    return False

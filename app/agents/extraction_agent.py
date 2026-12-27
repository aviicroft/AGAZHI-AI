"""Extraction Agent: hybrid regex + optional LLM indicator extraction linked to source messages."""

from __future__ import annotations

import json
import re
from typing import Any

from app.agents.llm_client import llm_chat_completion

_KNOWN_UPI_HANDLES = {
    "upi", "ybl", "ibl", "axl", "oksbi", "okaxis", "okhdfcbank", "okicici", "paytm", "apl",
    "sbi", "icici", "hdfcbank", "kotak", "barodampay", "fbl", "jio", "pingpay", "airtel",
    "postbank", "freecharge", "ikwik", "idfcbank", "indus", "pnb", "boi", "cnrb", "unionbank",
    "mahb", "yesbank", "rbl", "hsbc", "citi", "dbs", "slice", "jupiteraxis", "naviaxis",
    "fam", "superyes", "ptsbi", "pthdfc", "ptaxis", "ptyes",
}

EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
UPI_RE = re.compile(r"\b([a-zA-Z0-9._-]{2,64})@([a-zA-Z][a-zA-Z0-9]{1,30})\b")
URL_RE = re.compile(r"\bhttps?://[^\s<>'\",)]+", re.I)
DOMAIN_HINT_RE = re.compile(r"\b(?:www\.)?[a-zA-Z0-9-]+\.(?:xyz|top|shop|site|click|vip|club|online|info|app|co|in|com|net|org)/[^\s<>'\",)]+", re.I)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{5}[\s-]?\d{5}(?!\w)|(?<!\w)\+\d{10,14}(?!\w)")
ETH_WALLET_RE = re.compile(r"\b0x[a-fA-F0-9]{40}\b")
TRON_WALLET_RE = re.compile(r"\bT[1-9A-HJ-NP-Za-km-z]{33}\b")
BTC_WALLET_RE = re.compile(r"\b(?:bc1[a-zA-HJ-NP-Z0-9]{25,62}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})\b")
ALIAS_RE = re.compile(r"(?:\b(?:my name is|this is|i am|call me|ask for|handle is|username is)\s+)(@?[A-Za-z][A-Za-z0-9_.-]*(?:\s+[A-Z][a-zA-Z]+)?)", re.I)
HANDLE_RE = re.compile(r"(?:^|\s)@([a-zA-Z][a-zA-Z0-9_]{3,31})\b")
LOCATION_RE = re.compile(
    r"\b(?:from|based in|located in|office in|branch in|warehouse in|city is|live in)\s+([A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,})?)",
)

_STOP_ALIASES = {
    "here", "from", "calling", "writing", "sure", "available", "helping", "support", "agent",
    "official", "the", "a", "an", "your", "our", "not", "just", "very", "sorry", "ready",
}


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) > 10 and digits.startswith("91"):
        return digits[-10:]
    if len(digits) > 10:
        return digits
    return digits


def normalize_url(value: str) -> str:
    cleaned = value.strip().rstrip(".,;:!?)").lower()
    if not cleaned.startswith(("http://", "https://")):
        cleaned = "https://" + cleaned
    return cleaned


def normalize_indicator_value(indicator_type: str, value: str) -> str:
    val = value.strip()
    if indicator_type == "phone":
        return normalize_phone(val)
    if indicator_type == "url":
        return normalize_url(val)
    if indicator_type in {"upi", "email", "alias"}:
        return val.lower().lstrip("@") if indicator_type == "alias" else val.lower()
    if indicator_type == "wallet":
        return val.lower() if val.startswith("0x") else val
    return re.sub(r"\s+", " ", val).lower()


def _infer_classification(indicator_type: str, content: str, value: str) -> str:
    lower = content.lower()
    if indicator_type in {"url", "upi", "wallet", "email", "phone"}:
        if any(phrase in lower for phrase in ("my friend", "someone told", "heard that", "allegedly", "claims")):
            return "claim"
        return "observed"
    if indicator_type in {"location", "alias"}:
        # Self-reported identity/location details are treated as claims until verified
        return "claim"
    return "inference"


class ExtractionAgent:
    """Extracts cybercrime investigation indicators and links each to source_message_id."""

    LLM_SYSTEM_PROMPT = (
        "Extract investigative indicators from the provided message as strict JSON list. "
        "Allowed types: phone, upi, email, url, wallet, alias, location. "
        "Each element must be {\"type\": ..., \"value\": ..., \"classification\": \"observed|claim|inference\"}. "
        "Return ONLY valid JSON array, no markdown."
    )

    def extract(self, message_content: str, source_message_id: int | None = None, use_llm: bool = True) -> list[dict[str, Any]]:
        """Run regex extraction and optional LLM enrichment, deduplicated per type+normalized value."""
        results: dict[tuple[str, str], dict[str, Any]] = {}

        def _add(itype: str, value: str, classification: str, confidence: float, method: str) -> None:
            cleaned = value.strip().rstrip(".,;:!)")
            if not cleaned:
                return
            norm = normalize_indicator_value(itype, cleaned)
            if not norm:
                return
            key = (itype, norm)
            if key in results:
                if confidence > results[key]["confidence"]:
                    results[key]["confidence"] = confidence
                return
            results[key] = {
                "indicator_type": itype,
                "value": cleaned,
                "normalized_value": norm,
                "source_message_id": source_message_id,
                "classification": classification,
                "confidence": confidence,
                "notes": f"Extracted via {method}",
            }

        # 1. URLs
        url_spans: list[str] = []
        for match in URL_RE.finditer(message_content):
            raw = match.group(0).rstrip(".,;:!)")
            url_spans.append(raw)
            _add("url", raw, _infer_classification("url", message_content, raw), 0.95, "regex")

        for match in DOMAIN_HINT_RE.finditer(message_content):
            raw = match.group(0).rstrip(".,;:!)")
            if not any(raw in u for u in url_spans):
                _add("url", raw, _infer_classification("url", message_content, raw), 0.85, "regex")

        # 2. Emails (extract before UPI so user@domain.com is never misread as UPI)
        email_values: set[str] = set()
        for match in EMAIL_RE.finditer(message_content):
            raw = match.group(0)
            email_values.add(raw.lower())
            _add("email", raw, _infer_classification("email", message_content, raw), 0.96, "regex")

        # 3. UPI handles (exclude emails and known trailing TLD patterns)
        for match in UPI_RE.finditer(message_content):
            full = match.group(0)
            handle = match.group(2).lower()
            end_pos = match.end()
            # Skip if immediately followed by '.' (part of an email domain like user@gmail.com)
            if end_pos < len(message_content) and message_content[end_pos] == ".":
                continue
            if full.lower() in email_values:
                continue
            if handle in _KNOWN_UPI_HANDLES or (handle.startswith("ok") and len(handle) >= 4):
                _add("upi", full, _infer_classification("upi", message_content, full), 0.94, "regex")

        # 4. Crypto wallets
        for match in ETH_WALLET_RE.finditer(message_content):
            _add("wallet", match.group(0), "observed", 0.97, "regex(eth)")
        for match in TRON_WALLET_RE.finditer(message_content):
            _add("wallet", match.group(0), "observed", 0.95, "regex(tron)")
        for match in BTC_WALLET_RE.finditer(message_content):
            _add("wallet", match.group(0), "observed", 0.92, "regex(btc)")

        # 5. Phone numbers (avoid matching parts of crypto wallets / long numeric IDs)
        stripped_for_phone = URL_RE.sub(" ", ETH_WALLET_RE.sub(" ", TRON_WALLET_RE.sub(" ", BTC_WALLET_RE.sub(" ", message_content))))
        for match in PHONE_RE.finditer(stripped_for_phone):
            raw = match.group(0).strip()
            digits = re.sub(r"\D", "", raw)
            if 10 <= len(digits) <= 14:
                _add("phone", raw, _infer_classification("phone", message_content, raw), 0.9, "regex")

        # 6. Aliases / usernames
        for match in ALIAS_RE.finditer(message_content):
            cand = match.group(1).strip(".,;:")
            first_word = cand.split()[0].lower().lstrip("@")
            if first_word not in _STOP_ALIASES and len(cand) >= 3:
                _add("alias", cand, "claim", 0.72, "regex")
        for match in HANDLE_RE.finditer(message_content):
            cand = "@" + match.group(1)
            # avoid matching email domain or UPI handle
            start = match.start(1) - 1
            if start > 0 and message_content[start - 1].isalnum():
                continue
            _add("alias", cand, "observed", 0.75, "regex")

        # 7. Locations (self-reported claim)
        for match in LOCATION_RE.finditer(message_content):
            cand = match.group(1).strip(".,;:")
            if cand.lower() not in {"india", "here", "online", "telegram", "whatsapp"}:
                _add("location", cand, "claim", 0.7, "regex")

        # 8. Optional LLM hybrid enrichment
        if use_llm:
            llm_items = self._llm_extract(message_content)
            for item in llm_items:
                itype = str(item.get("type", "")).lower().strip()
                val = str(item.get("value", "")).strip()
                cls = str(item.get("classification", "inference")).lower().strip()
                if itype in {"phone", "upi", "email", "url", "wallet", "alias", "location"} and val:
                    if cls not in {"observed", "claim", "inference"}:
                        cls = "inference"
                    _add(itype, val, cls, 0.78, "llm_hybrid")

        return list(results.values())

    def _llm_extract(self, message_content: str) -> list[dict[str, Any]]:
        reply, _meta = llm_chat_completion(
            self.LLM_SYSTEM_PROMPT,
            [{"role": "user", "content": message_content}],
            temperature=0.0,
            max_tokens=280,
        )
        if not reply:
            return []
        try:
            cleaned = reply.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I | re.S)
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []

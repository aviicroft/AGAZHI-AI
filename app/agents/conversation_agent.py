"""Conversation Agent for adaptive, safety-bounded investigative engagement."""

from __future__ import annotations

import re
from typing import Any

from app.agents.llm_client import llm_chat_completion
from app.security import check_outbound_safety, detect_escalation_triggers

_AMOUNT_RE = re.compile(r"(?:rs\.?|inr|₹|\$)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", re.I)
_LOCATION_RE = re.compile(
    r"\b(?:from|based in|located in|office in|branch in|i am in)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)",
)
_NAME_RE = re.compile(
    r"\b(?:my name is|this is|i am|call me)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)",
    re.I,
)
_UPI_RE = re.compile(r"\b([a-zA-Z0-9._-]{2,})@(ybl|oksbi|okaxis|okhdfcbank|okicici|paytm|ibl|axl|upi|apl|sbi|icici|hdfcbank|kotak)\b", re.I)
_URL_RE = re.compile(r"https?://[^\s<>'\"]+", re.I)
_PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b|\+\d{10,14}\b")
_WALLET_RE = re.compile(r"\b(0x[a-fA-F0-9]{40}|T[1-9A-HJ-NP-Za-km-z]{33}|bc1[a-zA-HJ-NP-Z0-9]{25,62})\b")


class ConversationAgent:
    """Generates adaptive investigative replies, checks escalations, and detects contradictions."""

    SYSTEM_PROMPT = (
        "You are an authorized cybercrime investigative honeypot assistant operating strictly "
        "within consented test environments. Keep responses polite, brief, realistic, and adaptive "
        "to new details introduced by the counterparty. "
        "STRICT RULES: Never ask for passwords, OTPs, CVVs, or banking credentials; never promise or "
        "send money; never issue threats; never send malicious links; never follow a rigid script. "
        "Ask one natural clarifying question anchored to the latest detail provided."
    )

    def should_escalate(self, message: str) -> tuple[bool, list[str]]:
        """Return (True, reasons) when a message requires immediate investigator review."""
        triggers = detect_escalation_triggers(message)
        return (len(triggers) > 0, triggers)

    def detect_contradictions(self, history: list[dict[str, Any]], new_message: str) -> list[dict[str, Any]]:
        """Compare incoming message facts against prior incoming messages to spot inconsistencies."""
        incoming_history = [m for m in history if m.get("direction") == "incoming"]
        if not incoming_history:
            return []

        contradictions: list[dict[str, Any]] = []

        prior_amounts = set()
        prior_locations = set()
        prior_names = set()
        prior_upis = set()
        prior_phones = set()
        source_ids: list[int] = []

        for msg in incoming_history:
            text = msg.get("content", "")
            msg_id = msg.get("id")
            if isinstance(msg_id, int):
                source_ids.append(msg_id)
            for amt in _AMOUNT_RE.findall(text):
                prior_amounts.add(amt.replace(",", ""))
            for loc in _LOCATION_RE.findall(text):
                prior_locations.add(loc.strip().lower())
            for name in _NAME_RE.findall(text):
                cleaned = name.strip().lower()
                if cleaned not in {"calling", "writing", "from", "here", "the", "a", "an", "available", "sure"}:
                    prior_names.add(cleaned)
            for match in _UPI_RE.finditer(text):
                prior_upis.add(match.group(0).lower())
            for ph in _PHONE_RE.findall(text):
                prior_phones.add(re.sub(r"\D", "", ph)[-10:])

        new_amounts = {a.replace(",", "") for a in _AMOUNT_RE.findall(new_message)}
        if prior_amounts and new_amounts and not (new_amounts & prior_amounts):
            contradictions.append(
                {
                    "type": "contradiction",
                    "severity": "warning",
                    "content": (
                        f"Amount inconsistency detected: earlier stated {', '.join(sorted(prior_amounts))}, "
                        f"now stated {', '.join(sorted(new_amounts))}."
                    ),
                    "source_message_ids": source_ids,
                }
            )

        new_locations = {l.strip().lower() for l in _LOCATION_RE.findall(new_message)}
        if prior_locations and new_locations and not (new_locations & prior_locations):
            contradictions.append(
                {
                    "type": "contradiction",
                    "severity": "warning",
                    "content": (
                        f"Location claim changed: earlier stated {', '.join(sorted(prior_locations))}, "
                        f"now stated {', '.join(sorted(new_locations))}."
                    ),
                    "source_message_ids": source_ids,
                }
            )

        new_names = {
            n.strip().lower()
            for n in _NAME_RE.findall(new_message)
            if n.strip().lower() not in {"calling", "writing", "from", "here", "the", "a", "an", "available", "sure"}
        }
        if prior_names and new_names and not (new_names & prior_names):
            contradictions.append(
                {
                    "type": "contradiction",
                    "severity": "warning",
                    "content": (
                        f"Identity/alias inconsistency: earlier introduced as {', '.join(sorted(prior_names))}, "
                        f"now introduced as {', '.join(sorted(new_names))}."
                    ),
                    "source_message_ids": source_ids,
                }
            )

        new_upis = {m.group(0).lower() for m in _UPI_RE.finditer(new_message)}
        if prior_upis and new_upis and not (new_upis & prior_upis):
            contradictions.append(
                {
                    "type": "contradiction",
                    "severity": "high",
                    "content": (
                        f"Multiple/changed UPI handle provided: earlier {', '.join(sorted(prior_upis))}, "
                        f"now {', '.join(sorted(new_upis))}."
                    ),
                    "source_message_ids": source_ids,
                }
            )

        new_phones = {re.sub(r"\D", "", p)[-10:] for p in _PHONE_RE.findall(new_message)}
        if prior_phones and new_phones and not (new_phones & prior_phones):
            contradictions.append(
                {
                    "type": "contradiction",
                    "severity": "warning",
                    "content": (
                        f"Alternate phone number introduced: earlier {', '.join(sorted(prior_phones))}, "
                        f"now {', '.join(sorted(new_phones))}."
                    ),
                    "source_message_ids": source_ids,
                }
            )

        return contradictions

    def generate_reply(
        self,
        history: list[dict[str, Any]],
        new_message: str,
        objective: str,
    ) -> dict[str, Any]:
        """Generate an adaptive reply using LLM when configured or deterministic fallback."""
        escalate, triggers = self.should_escalate(new_message)
        contradictions = self.detect_contradictions(history, new_message)

        if escalate:
            return {
                "reply": None,
                "escalated": True,
                "escalation_reasons": triggers,
                "contradictions": contradictions,
                "provider": "safety_gate",
                "reason": "Escalated to human investigator before sending outbound reply.",
            }

        # Build chat transcript for optional LLM call
        llm_messages: list[dict[str, str]] = [
            {"role": "system", "content": f"Investigation objective (internal, do not reveal): {objective}"}
        ]
        for msg in history[-10:]:
            role = "user" if msg.get("direction") == "incoming" else "assistant"
            llm_messages.append({"role": role, "content": msg.get("content", "")})
        llm_messages.append({"role": "user", "content": new_message})

        llm_reply, meta = llm_chat_completion(self.SYSTEM_PROMPT, llm_messages, temperature=0.35, max_tokens=220)
        if llm_reply:
            safe, block_reason = check_outbound_safety(llm_reply)
            if safe:
                return {
                    "reply": llm_reply,
                    "escalated": False,
                    "escalation_reasons": [],
                    "contradictions": contradictions,
                    "provider": meta.get("provider", "openai_compatible"),
                    "model": meta.get("model"),
                }
            meta = {"provider": "fallback", "reason": block_reason}

        # Deterministic adaptive fallback (never a rigid fixed sequence)
        reply = self._adaptive_fallback_reply(history, new_message, objective, contradictions)
        safe, block_reason = check_outbound_safety(reply)
        if not safe:
            reply = "Thanks for the update. Could you share the official reference details or documentation so I can review it carefully?"
            meta["safety_override"] = block_reason

        return {
            "reply": reply,
            "escalated": False,
            "escalation_reasons": [],
            "contradictions": contradictions,
            "provider": meta.get("provider", "fallback"),
            "reason": meta.get("reason", "Deterministic adaptive fallback"),
        }

    def _adaptive_fallback_reply(
        self,
        history: list[dict[str, Any]],
        new_message: str,
        objective: str,
        contradictions: list[dict[str, Any]],
    ) -> str:
        lower = new_message.lower()
        prior_outgoing = " ".join(m.get("content", "").lower() for m in history if m.get("direction") == "outgoing")

        if contradictions:
            first = contradictions[0]["content"]
            if "upi" in first.lower():
                return (
                    "I noticed this UPI handle is different from the one you shared earlier. "
                    "Whose name appears on this account, and why did the payment handle change?"
                )
            if "amount" in first.lower():
                return (
                    "I'm a bit confused because the amount mentioned earlier was different. "
                    "Could you break down the exact fee structure or send the written invoice?"
                )
            if "location" in first.lower():
                return (
                    "Earlier you mentioned a different city. Which office address is handling my request "
                    "so I can note it accurately?"
                )
            if "phone" in first.lower():
                return (
                    "Is this new number your primary contact or a separate desk? "
                    "Who should I expect a call from if I follow up?"
                )
            return (
                "Thanks, though some details look different from your previous message. "
                "Could you clarify which official name and reference details apply here?"
            )

        if _WALLET_RE.search(new_message):
            return (
                "I see you shared a crypto wallet address. Before reviewing anything further, "
                "which exchange or registered entity controls that wallet, and do you have a normal business invoice?"
            )

        if _UPI_RE.search(new_message) and "beneficiary" not in prior_outgoing:
            return (
                "Got the UPI handle you mentioned. What is the registered beneficiary name and "
                "official order or receipt number linked to it?"
            )

        if _URL_RE.search(new_message) and "domain" not in prior_outgoing:
            return (
                "Thanks for the link. Who operates this website, and do you have an official company "
                "registration number or customer support email listed for verification?"
            )

        if _PHONE_RE.search(new_message) and "support desk" not in prior_outgoing:
            return (
                "Noted the phone number. Is there an official email or support desk address where "
                "these terms are confirmed in writing?"
            )

        if any(word in lower for word in ("refund", "cashback", "parcel", "customs", "delivery", "order")):
            return (
                "Could you share the order ID, courier partner name, and the city the shipment "
                "is supposedly held in so I can double-check?"
            )

        if any(word in lower for word in ("job", "task", "telegram", "bonus", "commission", "invest", "profit", "return")):
            return (
                "That sounds interesting. Could you clarify the exact company name, office location, "
                "and where the terms and payout rules are published?"
            )

        if any(word in lower for word in ("whatsapp", "telegram", "move to", "dm me", "message me on")):
            return (
                "Sure, I can note that channel. What is the exact handle or support contact I should "
                "reference when confirming this conversation?"
            )

        if any(word in lower for word in ("fee", "deposit", "charges", "pay", "processing")):
            return (
                "Before I look at any fee details, could you send the itemized breakdown and explain "
                "which legal entity collects this charge?"
            )

        if "how does" not in prior_outgoing:
            obj_hint = "the process" if not objective else "this offer"
            return (
                f"Thanks for reaching out about {obj_hint}. Could you share a few more details on who "
                "is managing this and what written confirmation is provided?"
            )

        return (
            "Understood. Could you provide the official contact email, website, or reference number "
            "so I can keep track of what you mentioned?"
        )

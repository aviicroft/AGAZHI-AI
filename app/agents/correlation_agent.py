"""Correlation Agent: cross-case indicator matching with mandatory investigator approval.

Safety rule: Correlation matches are investigative leads only. The agent never concludes
that two accounts belong to the same person.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models import CorrelationMatch, Indicator


def _url_host_parts(url: str) -> tuple[str, str]:
    try:
        parsed = urlparse(url if "://" in url else f"https://{url}")
        host = (parsed.hostname or "").lower().removeprefix("www.")
        parts = host.split(".")
        root = ".".join(parts[-2:]) if len(parts) >= 2 else host
        return host, root
    except Exception:
        return url.lower(), url.lower()


def _last_digits(value: str, n: int = 10) -> str:
    digits = re.sub(r"\D", "", value)
    return digits[-n:] if len(digits) >= n else digits


class CorrelationAgent:
    """Finds exact and weak-similarity cross-case leads without declaring identity."""

    def correlate_case(self, db: Session, case_id: int) -> list[CorrelationMatch]:
        source_indicators = (
            db.query(Indicator)
            .filter(Indicator.case_id == case_id, Indicator.verification_status != "REJECTED")
            .all()
        )
        if not source_indicators:
            return []

        other_indicators = (
            db.query(Indicator)
            .filter(Indicator.case_id != case_id, Indicator.verification_status != "REJECTED")
            .all()
        )

        created_or_existing: list[CorrelationMatch] = []
        existing_map = {
            (
                m.source_case_id,
                m.target_case_id,
                m.indicator_type,
                m.source_value,
                m.target_value,
                m.match_type,
            ): m
            for m in db.query(CorrelationMatch)
            .filter(CorrelationMatch.source_case_id == case_id)
            .all()
        }

        for src in source_indicators:
            for tgt in other_indicators:
                if src.indicator_type != tgt.indicator_type:
                    continue

                match_type: str | None = None
                reason = ""

                if src.normalized_value == tgt.normalized_value:
                    match_type = "exact"
                    reason = (
                        f"Exact normalized {src.indicator_type} match across cases "
                        f"(lead only — requires investigator verification)."
                    )
                else:
                    weak_reason = self._check_weak_similarity(src, tgt)
                    if weak_reason:
                        match_type = "weak_similarity"
                        reason = f"{weak_reason} (weak lead only — requires investigator approval)."

                if not match_type:
                    continue

                key = (
                    case_id,
                    tgt.case_id,
                    src.indicator_type,
                    src.value,
                    tgt.value,
                    match_type,
                )
                if key in existing_map:
                    created_or_existing.append(existing_map[key])
                    continue

                record = CorrelationMatch(
                    source_case_id=case_id,
                    target_case_id=tgt.case_id,
                    source_indicator_id=src.id,
                    target_indicator_id=tgt.id,
                    indicator_type=src.indicator_type,
                    source_value=src.value,
                    target_value=tgt.value,
                    match_type=match_type,
                    similarity_reason=reason,
                    status="PENDING",
                )
                db.add(record)
                existing_map[key] = record
                created_or_existing.append(record)

        db.commit()
        for item in created_or_existing:
            db.refresh(item)
        return created_or_existing

    def _check_weak_similarity(self, src: Indicator, tgt: Indicator) -> str | None:
        itype = src.indicator_type

        if itype == "phone":
            s10 = _last_digits(src.normalized_value, 10)
            t10 = _last_digits(tgt.normalized_value, 10)
            if len(s10) == 10 and s10 == t10:
                return "Normalized last-10-digit phone number match across different formatting/country prefixes"
            if len(s10) == 10 and len(t10) == 10 and s10[:8] == t10[:8]:
                return "Phone numbers share identical 8-digit prefix (possible sequential SIM block)"

        if itype == "url":
            s_host, s_root = _url_host_parts(src.normalized_value)
            t_host, t_root = _url_host_parts(tgt.normalized_value)
            if s_host and t_host and s_host == t_host:
                return f"URLs share identical hostname '{s_host}' with different paths"
            if s_root and t_root and s_root == t_root:
                return f"URLs share identical root domain '{s_root}'"

        if itype in {"upi", "email"}:
            s_user = src.normalized_value.split("@", 1)[0]
            t_user = tgt.normalized_value.split("@", 1)[0]
            if len(s_user) >= 5 and s_user == t_user:
                return f"Shared handle prefix '{s_user}' across different providers"

        if itype == "alias":
            s_clean = re.sub(r"[^a-z0-9]", "", src.normalized_value)
            t_clean = re.sub(r"[^a-z0-9]", "", tgt.normalized_value)
            if len(s_clean) >= 5 and (s_clean in t_clean or t_clean in s_clean):
                return "Alphanumeric substring overlap between self-reported aliases"

        return None

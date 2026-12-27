"""Unit tests for evidence vault JSON export and SHA-256 stability."""

import json
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base
from app.models import Case, Conversation, Finding, Indicator, Message
from app.services.evidence_service import (
    compute_sha256_bytes,
    compute_sha256_file,
    export_conversation_evidence,
)


def _make_memory_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, future=True)
    return Session()


def test_evidence_export_creates_file_with_stable_sha256(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "evidence_dir", tmp_path)
    db = _make_memory_session()
    try:
        case = Case(case_ref="EV-TEST-001", crime_category="Test Fraud", background="Synthetic test")
        db.add(case)
        db.commit()
        db.refresh(case)

        conv = Conversation(
            case_id=case.id,
            platform="telegram",
            account_identifier="tg_unit_test",
            status="ACTIVE",
            objective="Test objective",
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

        msg = Message(
            conversation_id=conv.id,
            direction="incoming",
            message_id="m-1",
            sender_role="suspect",
            content="Send fee to test.upi@ybl",
            delivery_status="received",
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)

        db.add(Indicator(
            case_id=case.id,
            conversation_id=conv.id,
            indicator_type="upi",
            value="test.upi@ybl",
            normalized_value="test.upi@ybl",
            source_message_id=msg.id,
            classification="observed",
        ))
        db.add(Finding(
            case_id=case.id,
            conversation_id=conv.id,
            finding_type="contradiction",
            severity="warning",
            content="Sample AI finding",
        ))
        db.commit()

        exp = export_conversation_evidence(db, conv.id, exported_by="pytest")
        out_path = Path(exp.file_path)
        assert out_path.exists()
        assert len(exp.sha256_hash) == 64

        # SHA-256 matches file bytes directly and is stable on re-computation
        disk_hash_1 = compute_sha256_file(out_path)
        disk_hash_2 = compute_sha256_bytes(out_path.read_bytes())
        assert disk_hash_1 == exp.sha256_hash
        assert disk_hash_2 == exp.sha256_hash

        # Raw messages are strictly separated from AI outputs
        parsed = json.loads(out_path.read_text(encoding="utf-8"))
        assert parsed["case_ref"] == "EV-TEST-001"
        assert len(parsed["raw_messages"]) == 1
        assert "ai_outputs_separate" in parsed
        assert len(parsed["ai_outputs_separate"]["extracted_indicators"]) == 1
        assert len(parsed["ai_outputs_separate"]["ai_findings"]) == 1
        assert "ai_findings" not in parsed["raw_messages"][0]
    finally:
        db.close()

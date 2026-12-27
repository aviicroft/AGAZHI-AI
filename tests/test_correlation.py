"""Unit tests for CorrelationAgent (exact & weak similarity across cases, approval required)."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.correlation_agent import CorrelationAgent
from app.database import Base
from app.models import Case, Indicator


def _make_memory_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, future=True)
    return Session()


def test_exact_match_and_weak_similarity_require_approval() -> None:
    db = _make_memory_session()
    try:
        c1 = Case(case_ref="TEST-C1", crime_category="UPI Scam", background="")
        c2 = Case(case_ref="TEST-C2", crime_category="Parcel Scam", background="")
        db.add_all([c1, c2])
        db.commit()
        db.refresh(c1)
        db.refresh(c2)

        # Exact phone match (normalized)
        db.add(Indicator(
            case_id=c1.id, indicator_type="phone", value="+91 9876543210",
            normalized_value="9876543210", classification="observed",
        ))
        db.add(Indicator(
            case_id=c2.id, indicator_type="phone", value="9876543210",
            normalized_value="9876543210", classification="observed",
        ))

        # Weak similarity on UPI prefix across different handles
        db.add(Indicator(
            case_id=c1.id, indicator_type="upi", value="demopay@ybl",
            normalized_value="demopay@ybl", classification="observed",
        ))
        db.add(Indicator(
            case_id=c2.id, indicator_type="upi", value="demopay@okicici",
            normalized_value="demopay@okicici", classification="observed",
        ))
        db.commit()

        agent = CorrelationAgent()
        matches = agent.correlate_case(db, c1.id)
        assert len(matches) == 2

        exact = [m for m in matches if m.match_type == "exact"]
        weak = [m for m in matches if m.match_type == "weak_similarity"]

        assert len(exact) == 1
        assert exact[0].indicator_type == "phone"
        assert exact[0].status == "PENDING"
        assert "requires investigator" in exact[0].similarity_reason.lower()

        assert len(weak) == 1
        assert weak[0].indicator_type == "upi"
        assert weak[0].status == "PENDING"
        assert "approval" in weak[0].similarity_reason.lower()

        # Re-running should be idempotent (no duplicate matches)
        matches_again = agent.correlate_case(db, c1.id)
        assert len(matches_again) == 2
    finally:
        db.close()

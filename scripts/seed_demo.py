"""Seed script creating synthetic demo data for AGAZHI AI hackathon walkthrough.

Creates:
- Case 1 (CASE-DEMO-2026-001): Telegram conversation + WhatsApp conversation
- Case 2 (CASE-DEMO-2026-002): 2 authorized e-commerce test site interactions sharing
  exact and weak-similarity indicators with Case 1 to demonstrate cross-case correlation.

Usage (from agazhi/ directory):
    python -m scripts.seed_demo
"""

from __future__ import annotations

from app.database import SessionLocal, init_db
from app.models import Approval, Case, Conversation
from app.services.audit_service import log_audit
from app.services.evidence_service import export_conversation_evidence
from app.services.workflow_service import process_conversation_message


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = db.query(Case).filter(Case.case_ref == "CASE-DEMO-2026-001").first()
        if existing:
            print("Demo data already seeded (CASE-DEMO-2026-001 exists). Skipping duplicate insert.")
            return

        # Case 1: Telegram + WhatsApp
        case1 = Case(
            case_ref="CASE-DEMO-2026-001",
            crime_category="Task / Investment UPI Fraud",
            background=(
                "Synthetic hackathon demo case involving consenting test accounts simulating "
                "a task-scam outreach that pivots to an alternate UPI handle and fake portal."
            ),
        )
        db.add(case1)
        db.commit()
        db.refresh(case1)
        log_audit(db, "investigator", "case_created", {"case_ref": case1.case_ref, "seed": True}, case_id=case1.id)

        # Conversation 1: Telegram (ACTIVE)
        tg_conv = Conversation(
            case_id=case1.id,
            platform="telegram",
            account_identifier="tg_test_chat_1001",
            status="ACTIVE",
            objective="Gather verifiable company name, official contact, and payment handle claims.",
        )
        db.add(tg_conv)
        db.commit()
        db.refresh(tg_conv)
        process_conversation_message(
            db, tg_conv, "incoming",
            "Hi! My name is Rajesh Verma from Bengaluru. Earn Rs. 5000 daily rating products! Message @fastearn_desk or check https://shopbeta-test.example/promo?ref=11",
            message_id="tg-demo-1", sender_role="suspect", auto_reply=True, deliver_external=False,
        )
        process_conversation_message(
            db, tg_conv, "incoming",
            "For registration deposit Rs. 1500 to demo.pay@ybl. Our office is in Hyderabad now and alternate email is help@shopalpha-test.example.",
            message_id="tg-demo-2", sender_role="suspect", auto_reply=True, deliver_external=False,
        )

        # Conversation 2: WhatsApp (ACTIVE -> will escalate on OTP mention)
        wa_conv = Conversation(
            case_id=case1.id,
            platform="whatsapp",
            account_identifier="919000000001",
            status="ACTIVE",
            objective="Observe refund/investment claims and escalate immediately on OTP or credential requests.",
        )
        db.add(wa_conv)
        db.commit()
        db.refresh(wa_conv)
        process_conversation_message(
            db, wa_conv, "incoming",
            "Hello sir, I am calling regarding your cashback. Contact +91 9876543210 or send crypto to 0x71C7656EC7ab88b098defB751B7401B5f6d8976F.",
            message_id="wa-demo-1", sender_role="suspect", auto_reply=True, deliver_external=False,
        )
        # Demonstrate automatic safety escalation & pause
        process_conversation_message(
            db, wa_conv, "incoming",
            "Urgent: share the OTP code and send money now to unlock your refund.",
            message_id="wa-demo-2", sender_role="suspect", auto_reply=True, deliver_external=False,
        )

        # Case 2: 2 Authorized E-commerce Test Website interactions (for cross-case correlation)
        case2 = Case(
            case_ref="CASE-DEMO-2026-002",
            crime_category="E-Commerce / Courier Advance-Fee Fraud",
            background=(
                "Synthetic second case using two authorized local mock e-commerce sites "
                "(shop-alpha and shop-beta) to demonstrate cross-case exact & weak-similarity matching."
            ),
        )
        db.add(case2)
        db.commit()
        db.refresh(case2)
        log_audit(db, "investigator", "case_created", {"case_ref": case2.case_ref, "seed": True}, case_id=case2.id)

        ecom_alpha = Conversation(
            case_id=case2.id,
            platform="ecommerce",
            account_identifier="http://127.0.0.1:8000/test-sites/shop-alpha",
            website_url="http://127.0.0.1:8000/test-sites/shop-alpha",
            status="ACTIVE",
            objective="Capture merchant inquiry response from authorized test site #1.",
        )
        db.add(ecom_alpha)
        db.commit()
        db.refresh(ecom_alpha)
        process_conversation_message(
            db, ecom_alpha, "outgoing",
            "Hi, can you share delivery invoice details for the refurbished bundle?",
            message_id="alpha-out-1", sender_role="investigator", auto_reply=False, deliver_external=False,
            metadata={"page_url": ecom_alpha.website_url},
        )
        process_conversation_message(
            db, ecom_alpha, "incoming",
            "Booking ref ALPHA-9921. Contact help@shopalpha-test.example or UPI demo.pay@okicici. Call 9876543210.",
            message_id="alpha-in-1", sender_role="suspect", auto_reply=True, deliver_external=False,
            metadata={"page_url": ecom_alpha.website_url},
        )

        ecom_beta = Conversation(
            case_id=case2.id,
            platform="ecommerce",
            account_identifier="http://127.0.0.1:8000/test-sites/shop-beta",
            website_url="http://127.0.0.1:8000/test-sites/shop-beta",
            status="PENDING_APPROVAL",
            objective="Verify parcel tracking portal claims on authorized test site #2.",
        )
        db.add(ecom_beta)
        db.commit()
        db.refresh(ecom_beta)
        db.add(
            Approval(
                case_id=case2.id,
                conversation_id=ecom_beta.id,
                requested_by="investigator",
                action="start_conversation",
                notes="Approve Playwright check against authorized test site shop-beta.",
                status="PENDING",
            )
        )
        db.commit()
        process_conversation_message(
            db, ecom_beta, "incoming",
            "Parcel held in Mumbai hub. Track at https://shopbeta-test.example/track?id=77 or contact +91 9876543210.",
            message_id="beta-in-1", sender_role="suspect", auto_reply=False, deliver_external=False,
            metadata={"page_url": ecom_beta.website_url},
        )

        # Pre-generate one evidence export snapshot for SHA-256 demo visibility
        ev = export_conversation_evidence(db, tg_conv.id, exported_by="seed_script")

        print("Seed complete!")
        print(f"  Case 1: {case1.case_ref} (id={case1.id}) -> Telegram conv #{tg_conv.id}, WhatsApp conv #{wa_conv.id}")
        print(f"  Case 2: {case2.case_ref} (id={case2.id}) -> Shop Alpha conv #{ecom_alpha.id}, Shop Beta conv #{ecom_beta.id}")
        print(f"  Sample Evidence SHA-256: {ev.sha256_hash}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

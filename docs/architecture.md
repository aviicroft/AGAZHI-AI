# AGAZHI AI — System Architecture

## Overview
AGAZHI AI is an authorized, human-in-the-loop cybercrime investigation MVP combining multi-platform messaging connectors, four cooperating AI agents, a tamper-evident SHA-256 evidence vault, and structured PDF/CSV/XLSX reporting.

## Components
1. **Dashboard UI (`app/ui/dashboard.html`)** — Single-page HTML + vanilla JS interface exposing live connector status, case/conversation management, raw message viewer with source-message anchoring, investigator controls (`Approve`, `Pause`, `Resume`, `Takeover`, `Stop AI`), correlation approvals, audit logs, and export buttons.
2. **FastAPI API Layer (`app/api/`)** — REST endpoints for cases, conversations, indicators, cross-case correlations, approvals, reports, evidence exports, connector testing, and Telegram/WhatsApp webhooks.
3. **Orchestration Workflow (`app/services/workflow_service.py`)** — Coordinates raw message persistence, indicator extraction, cross-case correlation, escalation gating, adaptive reply generation, connector delivery, and audit logging.
4. **AI Agent Layer (`app/agents/`)**
   - **Conversation Agent**: OpenAI-compatible LLM or adaptive deterministic fallback; checks escalation triggers (`otp`, `password`, `cvv`, threats, urgent payment); detects factual contradictions; enforces outbound safety guardrails.
   - **Extraction Agent**: Hybrid regex + optional LLM extraction for `phone`, `upi`, `email`, `url`, `wallet`, `alias`, and `location`. Links every indicator to `source_message_id` and classifies as `observed`, `claim`, or `inference`.
   - **Correlation Agent**: Cross-case exact normalized matching and weak-similarity matching (phone suffix/prefix, URL host/root domain, handle prefix, alias overlap). Never declares conclusive identity; creates `PENDING` leads requiring investigator approval.
   - **Profiling Agent**: Builds conversation-level intelligence profiles with indicator breakdowns, contradictions, escalations, unresolved questions, and suggested fraud categories explicitly flagged as investigative leads.
5. **Connector Framework (`app/connectors/`)**
   - Unified `BaseConnector` ABC (`connect`, `receive_message`, `send_message`, `get_status`).
   - Honest state machine: `CONNECTED`, `RESTRICTED`, `PENDING_APPROVAL`, `ERROR`.
   - Telegram (Bot API), WhatsApp (Meta Graph API v19.0), Messenger/Instagram/X (pending review implementations), and E-Commerce (Playwright strictly allowlisted to approved URLs, stopping on CAPTCHA/login walls).
6. **Storage & Integrity Layer (`app/models.py`, `app/services/evidence_service.py`)**
   - **Strict Separation**: Raw `messages` rows are stored immutably apart from `indicators`, `findings` (contradictions/escalations/errors), and `correlation_matches`.
   - **Evidence Vault**: Canonical JSON export written to `storage/evidence/` with SHA-256 digest stored in SQLite (`evidence_exports`).
   - **Audit Log**: Every AI action and investigator intervention is recorded in `audit_logs`.

## Data Flow
```
Incoming Message (Webhook / Simulator / Playwright)
  -> Store immutable raw record in `messages` + audit log
  -> Extraction Agent -> `indicators` (linked via `source_message_id`)
  -> Correlation Agent -> `correlation_matches` (status=PENDING)
  -> Conversation Agent:
       - Contradiction check -> `findings` (separate from raw messages)
       - Escalation trigger -> auto-PAUSE + `approvals` (PENDING) + halt reply
       - Otherwise -> outbound safety check -> reply stored in `messages`
            -> optional live connector delivery (errors logged in `findings`)
  -> Evidence Export -> canonical JSON + SHA-256 -> cited inside PDF/CSV/XLSX reports
```

# AGAZHI AI

**Agentic AI-Powered Interactive Honeypot and Evidence-Linked Investigation Platform for Cybercrime Suspect Identification and Profiling.**

> Built as a complete, runnable hackathon MVP in **FastAPI + SQLite + vanilla HTML/JS + Playwright** with strict ethical guardrails, honest connector status reporting, human-in-the-loop investigator controls, and SHA-256 evidence integrity.

## Key Features
- **4 Cooperating AI Agents**: Conversation (adaptive + safety escalation + contradiction detection), Extraction (hybrid regex + optional LLM linked to `source_message_id`), Correlation (cross-case exact & weak similarity, approval required), and Profiling (evidence-linked investigative leads).
- **Honest Multi-Platform Connectors**: Telegram Bot API, WhatsApp Cloud API v19.0 (sandbox-aware), Messenger/Instagram/X (honest `PENDING_APPROVAL` until App Review), and Playwright E-Commerce connector strictly restricted to authorized URLs.
- **2 Built-In Authorized Test Websites**: `/test-sites/shop-alpha` and `/test-sites/shop-beta` for safe local Playwright demonstrations.
- **Evidence Vault with SHA-256**: Raw conversation records stored immutably apart from AI outputs; exported as canonical JSON with SHA-256 digest.
- **Reports**: Styled PDF (ReportLab), CSV, and multi-sheet XLSX (openpyxl) reports embedding evidence SHA-256 references.
- **Single-Page Investigator Dashboard**: Approve, Pause, Resume, Takeover, Stop AI, source-message highlighting, correlation approval, audit trail, and connector status table.

## Quick Start

```bash
cd agazhi
python -m pip install -r requirements.txt
cp .env.example .env
# Optional: install Chromium for Playwright e-commerce tests
playwright install chromium

# Seed synthetic demo data (2 cases, Telegram, WhatsApp, 2 e-commerce test interactions)
python -m scripts.seed_demo

# Run the server
uvicorn app.main:app --reload
```

Open:
- **Dashboard**: http://127.0.0.1:8000/
- **OpenAPI / Swagger Docs**: http://127.0.0.1:8000/docs
- **Authorized Test Shop Alpha**: http://127.0.0.1:8000/test-sites/shop-alpha
- **Authorized Test Shop Beta**: http://127.0.0.1:8000/test-sites/shop-beta

## Running Tests

```bash
pytest -v
```

## Documentation
- [Architecture](docs/architecture.md)
- [Connector Setup & Access Status](docs/connector_docs.md)
- [Known Limitations](docs/known_limitations.md)
- [Hackathon Demo Script (6 Required Demos)](docs/demo_script.md)

## Safety & Ethics Notice
- Never claim a connector is `CONNECTED` unless credentials are present and a live test succeeds.
- Never bypass authentication, CAPTCHA, rate limits, or platform permissions.
- Never solicit OTPs/passwords/CVVs, execute financial transactions, or send malicious content.
- AI inferences and cross-case correlations are investigative leads only — not conclusive identity.
- Use test accounts, consenting participants, and authorized websites only.

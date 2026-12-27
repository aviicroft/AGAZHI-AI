# AGAZHI AI — Known Limitations & Ethical Boundaries

1. **Messenger, Instagram, and X are `PENDING_APPROVAL`**:
   Full connector interfaces and payload parsers are implemented, but live outbound/inbound messaging is blocked pending Meta App Review (`pages_messaging`, `instagram_manage_messages`) and X developer tier DM approvals. The platform refuses to claim these are live.
2. **WhatsApp Sandbox Scope**:
   The WhatsApp Cloud API v19.0 integration is built for authorized sandbox/test phone numbers only. Even when live credentials succeed, `WHATSAPP_SANDBOX_MODE=true` honestly reports status as `RESTRICTED`.
3. **E-Commerce Limited to Authorized Test Sites**:
   The Playwright connector enforces an explicit allowlist (`ECOMMERCE_APPROVED_URLS`). By default, only the 2 local synthetic test storefronts (`/test-sites/shop-alpha` and `/test-sites/shop-beta`) are permitted.
4. **No CAPTCHA, Auth, or Rate-Limit Bypass**:
   If an e-commerce page displays a CAPTCHA/anti-bot challenge or login wall, Playwright halts immediately, records the limitation in the evidence metadata, and logs the error.
5. **LLM Deterministic Fallback Mode**:
   When `LLM_API_KEY` is not configured (or if an upstream LLM call fails), AGAZHI AI switches cleanly to deterministic adaptive replies and regex-based extraction. Extraction recall on noisy/slang text is lower in fallback mode than with an LLM enabled.
6. **Indicators & Correlations Are Leads Only**:
   AI inferences, fraud classifications, and cross-case indicator matches (especially `weak_similarity` matches) cannot conclusively prove identity. Investigator verification and lawful corroboration are always required.
7. **Single-Node SQLite MVP**:
   SQLite and local filesystem evidence storage are designed for rapid hackathon demonstration. Production deployment would require PostgreSQL, object storage with WORM/object-lock retention, full RBAC/SSO, and TLS termination.
8. **No Credential/OTP Solicitation or Financial Transactions**:
   Outbound safety guardrails block AI replies asking for OTPs, passwords, CVVs, money transfers, or malicious links. Incoming messages triggering those terms auto-pause the conversation for human review.

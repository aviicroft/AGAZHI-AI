# AGAZHI AI — Hackathon Demo Script (6 Required Demonstrations)

Before starting:
```bash
cd agazhi
pip install -r requirements.txt
python -m scripts.seed_demo
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000/` in your browser.

---

### Demo 1: Live Telegram + WhatsApp Messaging (and Honest Status)
1. Point out the **Connector Status Strip** at the top and the **Connector Status Table** below.
   - Without credentials, Telegram and WhatsApp honestly display `PENDING_APPROVAL` (and Messenger/Instagram/X show `PENDING_APPROVAL` pending App Review).
   - E-commerce displays `RESTRICTED` (strictly allowlisted to the 2 authorized local test sites: `/test-sites/shop-alpha` and `/test-sites/shop-beta`).
2. **With consenting test credentials in `.env`**: click **Test** on `telegram` and `whatsapp`.
   - Telegram transitions to `CONNECTED` only after `getMe` succeeds.
   - WhatsApp transitions to `RESTRICTED` (sandbox) or `CONNECTED` only after Graph API `v19.0` probe succeeds.
3. Send a message from the consenting test Telegram/WhatsApp account to the webhook endpoint (or test via `/docs` webhook payload). Show the incoming message appearing in the raw conversation timeline and audit log.

---

### Demo 2: Adaptive Conversation with Unexpected New Info
1. Select `CASE-DEMO-2026-001` → **Telegram** conversation (`#1`).
2. Show how the AI reacted differently when the counterparty introduced:
   - a city/name claim + URL (`https://shopbeta-test.example/promo?ref=11`)
   - a UPI handle (`demo.pay@ybl`) + **changed city** (`Hyderabad` vs earlier `Bengaluru`).
3. Send a new unexpected incoming message in the simulator, e.g.:
   > `Actually send it to backup.pay@okaxis instead, amount is Rs. 2900.`
4. Point out:
   - The AI adapts directly to the **new UPI handle and amount inconsistency** (no rigid script!).
   - The **Evidence-Linked Profile** panel immediately logs a **contradiction** finding separate from raw messages.

---

### Demo 3: Extraction with Source-Message Links
1. Look at the **Extracted Indicators** table for `CASE-DEMO-2026-001`.
2. Show extracted `phone`, `upi`, `email`, `url`, `wallet`, `alias`, and `location` rows, each with:
   - `classification` badge (`observed` vs `claim` vs `inference`)
   - clickable **`msg #N`** source link.
3. Click **`msg #N`** — the dashboard smoothly scrolls to and **highlights the exact raw message** in yellow.
4. Click **Accept** or **Reject** on an indicator to show investigator verification persisted and audit-logged.

---

### Demo 4: Cross-Case Correlation with Mandatory Approval
1. Select `CASE-DEMO-2026-001` or `CASE-DEMO-2026-002`.
2. Look at the **Cross-Case Correlation Suggestions** table:
   - **Exact match** (`phone`: `+91 9876543210` ↔ `9876543210`, normalized).
   - **Exact match** (`email`: `help@shopalpha-test.example`).
   - **Weak similarity** (`upi`: `demo.pay@ybl` ↔ `demo.pay@okicici`, shared handle prefix; `url`: same root domain `shopbeta-test.example`).
3. Highlight that every match starts as `PENDING` with the notice *"lead only — requires investigator approval"*.
4. Click **Approve** on one exact match and **Reject** on a weak lead, then verify both actions appear in the **Audit Log**.

---

### Demo 5: Investigator Pause + Manual Review + Approve/Reject
1. Select `CASE-DEMO-2026-001` → **WhatsApp** conversation (`#2`).
2. Show that the seeded message *"share the OTP code and send money now"* automatically triggered **Escalation**, **paused** the conversation, **blocked** any AI reply, and queued a **Pending Approval**.
3. Use the **Pending Approvals** panel to review and click **Approve** or **Reject**.
4. Also demonstrate the direct investigator toolbar controls on any conversation: **Pause**, **Resume**, **Takeover**, and **Stop AI**. Show that every control updates status and writes an `investigator` entry to the Audit Log.

---

### Demo 6: Evidence JSON + PDF/CSV/XLSX Export with SHA-256
1. With `CASE-DEMO-2026-001` and Telegram conversation `#1` selected, click **Export Evidence JSON (SHA-256)**.
2. Copy the displayed 64-character **SHA-256** digest and download the JSON file. Show that `raw_messages` are strictly separated from `ai_outputs_separate`.
3. Click **Export PDF Report**, **Export CSV**, and **Export XLSX**.
4. Open the generated PDF and point out:
   - Case info, platforms/accounts, suggested fraud classification (labeled lead only)
   - Extracted indicators linked to `Src Msg` IDs
   - Cross-case correlation leads & approval statuses
   - Contradictions, unverified claims, and recommended follow-ups
   - **Section 8: Exact matching SHA-256 digest** of the exported evidence JSON.

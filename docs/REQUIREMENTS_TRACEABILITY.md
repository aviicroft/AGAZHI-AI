# Official requirements and implementation checklist

Source — Agentic AI-Powered Interactive Honeypots for Cybercrime Suspect Identification and Profiling, sections A through F. IDs Ba through Bn correspond to the parenthesized subsections. C1 through C17 follow table order. VERIFIED refers only to the stated acceptance scope. Incomplete rows retain their blockers. The partial implementation state describes the local subset only. No live verification is claimed.

Tests named test_* are in backend/test_app.py. Demo and startup refer to e2e/demo.py and e2e/startup.py. Logs are in verification/.

| ID | Requirement | Module | Source | Acceptance | Test | Status | Evidence | Remaining blocker |
|---|---|---|---|---|---|---|---|---|
|A|Approved multi-platform engagement|connectors|backend/connectors.py|Manage approved conversations from real accounts|test_webhook|BLOCKED_BY_CREDENTIALS|backend.log|Two provider demonstrations|
|Ba|Messaging connectivity|connectors|backend/connectors.py|Receive and send on authorized accounts with separate histories|test_whatsapp_contract|BLOCKED_BY_CREDENTIALS|backend.log|Provider accounts and permissions|
|Bb|Adaptive storefronts|shops|backend/shops.py|Send and receive with both layouts on each approved site|demo|VERIFIED|e2e.log|—|
|Bc|Case and scope|main|backend/main.py|Store complaint, background, lead fields, scope, expiry and limits|test_access + test_cancel + demo|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log, e2e.log|Permitted actions fixed by channel, escalation text advisory|
|Bd|Autonomous conversation|agents|backend/agents.py|Respond adaptively and safely to changed context|test_model + test_cancel|BLOCKED_BY_CREDENTIALS|backend.log|OpenAI account and adaptive live trial|
|Be|Four coordinated agents|agents|backend/agents.py|Show context, extraction, matching and profile exchange|test_evidence + test_model|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Rule functions verified locally, autonomous coordination unverified|
|Bf|Source-linked extraction|agents|backend/agents.py|Classify all stated identifier families with provenance|test_evidence|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Label-based coverage only, no semantic model extraction|
|Bg|Correlation|agents|backend/agents.py|Distinguish shared identifiers, similar narratives and conflicting claims|test_evidence + test_weak_link + test_cross_case_boundaries|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Cross-case matching limited to exact values|
|Bh|Behaviour|agents|backend/agents.py|Classify fraud narratives with contextual reasons|test_evidence|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Keyword rules only, full categories untested|
|Bi|Dashboard|App|frontend/src/App.tsx|Show account state, conversations, indicators, alerts and activity|demo|IMPLEMENTED_NOT_LIVE_VERIFIED|e2e.log|No live delivery or provider alerts|
|Bj|Intervention|main|backend/main.py|Approve, pause, take over, correct and audit|test_cancel + test_evidence + demo|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log, e2e.log|Manual outbound limited to local labs|
|Bk|Account profiles|schema_v1|backend/schema_v1.py|Present account summaries, open questions, contradictions and references|test_evidence|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Projection only, incomplete summary and profile review tests|
|Bl|Evidence preservation|reports|backend/reports.py|Preserve original records, interventions, failures, attachments and digests|test_evidence|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|No attachment storage or delivery reconciliation|
|Bm|Reports|reports|backend/reports.py|Export linked timeline, findings and tables|demo + test_evidence + test_pdf_pagination|VERIFIED|backend.log, e2e.log|—|
|Bn|Connector interface|connectors|backend/connectors.py|Abstract messaging, history, status, errors and attachments|test_contract|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Partial capabilities and unconnected X transport|
|C1|Case reference|main|backend/main.py|Unique investigator input of 2 to 60 word characters or hyphens · Reference to a test file|demo|VERIFIED|e2e.log|—|
|C2|Platform|main|backend/main.py|Enumerated channel, lab or shop · Does not prove external connectivity|demo|VERIFIED|e2e.log|—|
|C3|Account identifier|main|backend/main.py|Consented participant identifier with approved syntax · External peer must match configured ID|demo|VERIFIED|e2e.log|—|
|C4|Integration status|connectors|backend/connectors.py|Environment checks at request time · Restricted or pending, no verified flag promotion|test_webhook|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|No live verification lifecycle|
|C5|Conversation status|main|backend/main.py|Server transition table and scope reset · State alone cannot override expiry|test_cancel|VERIFIED|backend.log|—|
|C6|History|main|backend/main.py|Original incoming or outgoing text and direction · External payload stored separately when available|demo|VERIFIED|e2e.log|—|
|C7|AI actions|agents|backend/agents.py|Controller actions and guarded AI replies · Mock response tests only|test_model|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Fixture decisions only|
|C8|Extracted identifiers|agents|backend/agents.py|Literal matches with original message FK · Presence is not ownership|test_evidence|VERIFIED|backend.log|—|
|C9|Associated accounts|agents|backend/agents.py|Paired message IDs or computed authorized pairs · Requires human review|test_cross_case_boundaries|VERIFIED|backend.log|—|
|C10|Fraud classification|agents|backend/agents.py|Keyword categories or Unknown · Tentative only|demo|IMPLEMENTED_NOT_LIVE_VERIFIED|e2e.log|Keyword detection|
|C11|Behavioural findings|agents|backend/agents.py|Rule explanation supported by message ID · Review required|test_weak_link|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Limited patterns|
|C12|Identity information|agents|backend/agents.py|Observed values and labelled claims · No real identity resolution|test_evidence|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Labelled synthetic claims only|
|C13|Evidence reference|schema_v1|backend/schema_v1.py|UUID with case and thread foreign keys · Reference retained in package|test_evidence|VERIFIED|backend.log|—|
|C14|AI assessment|agents|backend/agents.py|Controller decisions only · Model assessment unavailable|none|NOT_IMPLEMENTED|None|No model assessment stored|
|C15|Human verification|main|backend/main.py|Pending, accepted or rejected by authorized user · Applies to a finding only|test_evidence|VERIFIED|backend.log|—|
|C16|Remarks|main|backend/main.py|Nonempty note attached to a review event · Original content unchanged|test_evidence|VERIFIED|backend.log|—|
|C17|Report export|reports|backend/reports.py|Hash recorded at download generation · Integrity check only|demo|VERIFIED|e2e.log|—|
|D1|Real integrations|connectors|backend/connectors.py|Prove at least two real messaging integrations|test_webhook|BLOCKED_BY_CREDENTIALS|backend.log|No live credentials|
|D2|Supported APIs|connectors|backend/connectors.py|Confirm authorized API and platform grants|test_contract|BLOCKED_BY_PERMISSIONS|backend.log|Account grants unverified|
|D3|Consent and test scope|shops|backend/shops.py|Limit contacts and browser origins to authorized tests|demo + test_webhook|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log, e2e.log|External consent must be attested independently|
|D4|Initial approval|main|backend/main.py|Require approval before engagement and reject scope changes|test_cancel + test_scope_expiry|VERIFIED|backend.log|—|
|D5|Respect restrictions|shops|backend/shops.py|Stop on access challenges and respect rate limits|demo + e2e/test_shop_boundaries.py|IMPLEMENTED_NOT_LIVE_VERIFIED|e2e.log, boundaries.log|Live provider limits unverified|
|D6|Prohibited actions|agents|backend/agents.py|Exclude solicitation, financial transactions and unsafe actions|test_model|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|No comprehensive adversarial review|
|D7|Supported leads|main|backend/main.py|Show traceable leads subject to human review|test_evidence + test_cross_case_boundaries|VERIFIED|backend.log|—|
|D8|Separate originals|schema_v1|backend/schema_v1.py|Keep originals separate from corrections|test_evidence|VERIFIED|backend.log|—|
|D9|Information protection|main|backend/main.py|Protect records, permissions and external processing|test_access + test_cross_case_boundaries|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Hosting encryption and formal review pending|
|D10|Unavailable status|connectors|backend/connectors.py|Report restrictions and never infer connectivity|test_webhook|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Granular live status and provider error reporting incomplete|
|E1|Two live channels and two shops|connectors|backend/connectors.py|Verify Telegram and WhatsApp plus two shop designs|demo + test_whatsapp_contract|BLOCKED_BY_CREDENTIALS|backend.log, e2e.log|Real accounts, model and ingress|
|E2|Unexpected AI turn|agents|backend/agents.py|React to unexpected information without a script|test_model|BLOCKED_BY_CREDENTIALS|backend.log|Approved model access|
|E3|Multiple indicators|agents|backend/agents.py|Extract several values with message provenance|test_evidence + demo|VERIFIED|backend.log, e2e.log|—|
|E4|Shared identifier|agents|backend/agents.py|Show a shared value across two synthetic threads|test_evidence + demo|VERIFIED|backend.log, e2e.log|—|
|E5|Pause and review|App|frontend/src/App.tsx|Pause, inspect and review a proposed association|demo + test_weak_link|VERIFIED|backend.log, e2e.log|—|
|E6|Export and verify|reports|backend/reports.py|Export original conversations, indicators and report with integrity checks|demo + test_evidence|VERIFIED|backend.log, e2e.log|—|
|F1|Source and application|main|backend/main.py|Run source application with full required live capabilities|demo|IMPLEMENTED_NOT_LIVE_VERIFIED|e2e.log|Live workflows pending|
|F2|Setup|run|run.py|Reproduce setup and deployment|startup + e2e/compose.py|VERIFIED|startup.log, postgres.log, compose.log, compose-smoke.json|—|
|F3|Connectors|connectors|backend/connectors.py|Submit all supported connector functions and restrictions|test_contract|IMPLEMENTED_NOT_LIVE_VERIFIED|backend.log|Missing history and attachment coverage|
|F4|API details|docs|docs/SUBMISSION_CHECKLIST.md|Document setup and confirm external permissions|documentation|BLOCKED_BY_PERMISSIONS|docs/SUBMISSION_CHECKLIST.md|Account-specific grants unverified|
|F5|Live proof|connectors|backend/connectors.py|Supply genuine live transcripts and delivery proof|none|BLOCKED_BY_CREDENTIALS|None|Live accounts unavailable|
|F6|Test accounts|run|run.py|Configure demo users and test environments|startup + demo|IMPLEMENTED_NOT_LIVE_VERIFIED|e2e.log, startup.log + postgres.log|Live participants pending|
|F7|Samples|reports|backend/reports.py|Provide synthetic conversation and intelligence samples|demo|VERIFIED|e2e.log, samples/example.zip|—|
|F8|Example report|reports|backend/reports.py|Provide readable evidence-linked example|demo + test_pdf_pagination|VERIFIED|backend.log, e2e.log, samples/example.pdf|—|
|F9|Limitations|docs|docs/SUBMISSION_CHECKLIST.md|Identify limitations and remaining permissions|documentation|VERIFIED|docs/SUBMISSION_CHECKLIST.md|—|

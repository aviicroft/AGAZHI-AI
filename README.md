# AGAZHI AI — அகழி AI

**From Digital Conversations to Evidence-Linked Intelligence.**

This authorized-test investigation workspace brings conversations, source-linked observations and human review together. A reviewer can trace a shared identifier to its original statements without treating a match as proof of identity.

**Setting up credentials?** Start with [which keys you need](#1-decide-what-you-need), then open the [annotated template](.env.example), [AI setup guide](docs/API_CONFIGURATION.md), [messaging guide](docs/PLATFORM_INTEGRATIONS.md) or [individual configuration examples](docs/examples/README.md).

### Verified local workflow

- Sign in, create a test case, set a future scope expiry and approve a participant.
- Record synthetic messages and run enquiries on two local storefronts in two layouts each.
- Inspect literal indicators, compare source records, pause a thread and record a human decision. Server tests also cover manual takeover, restricted cross-case matching and rejection.
- Download evidence-linked PDF reports, CSV, XLSX and ZIP evidence with SHA-256 checks. See [the example report](samples/example.pdf) and [synthetic archive](samples/example.zip).

### Quick start

For a prepared Windows checkout with the virtual environment and built assets, run the following from the project root.

```powershell
.venv\Scripts\python run.py
```

On first use choose a password of 12 to 128 characters for **admin**. Visit http://127.0.0.1:8080. No environment variables are required locally. The launcher applies Alembic migrations, preserves backend/agazhi.db and starts the two shops. No default case is injected. Use [installation](docs/INSTALLATION.md) for a clean checkout with Python 3.12, Node 24 and Edge. Follow the [demo guide](docs/DEMONSTRATION_GUIDE.md) for the first case.

For Compose, copy .env.example to .env and set independent random ADMIN_PASSWORD, JWT_SECRET and POSTGRES_PASSWORD values. Run `docker compose up --build --wait`. See [deployment](docs/DEPLOYMENT.md) and [the verification report](verification/FINAL_VERIFICATION_REPORT.md) for service checks.

## Set up API keys, providers and models

**Start with Lab A and both external switches off.** This verifies the case workflow without a provider account. For a model-generated question, use **OpenAI** and try **`gpt-5.4-mini`** if your API project permits it. For a live channel, first check Telegram or WhatsApp with AI disabled. This order isolates setup problems and avoids accidental outbound replies.

### 1. Decide what you need

|Your goal|What to obtain|External AI|Test messaging|
|---|---|---|---|
|Local cases, extraction, review, shop enquiries and reports|No API key|false|false|
|Run the five Compose services|Generate three local secrets as described below|false|false|
|Try the AI in a synthetic Lab thread|OpenAI project key and a compatible model ID|true|false|
|Receive a test message without an AI response|One test platform, approved peer, HTTPS callback and channel credentials|false|true|
|Test an automatic reply to a consenting peer|Both the validated model and that one authorized channel|true|true|

The switches are **global**. A complete credential group can enable a channel when you switch messaging on. Close unrelated threads and leave unrelated credential groups empty. A participant's consent to exchange messages must also cover external model processing before enabling both switches.

### 2. Create your private configuration

Run these commands in PowerShell from the folder containing `run.py`. The guard preserves an existing configuration.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
notepad.exe .env
```

Use the annotated [root template](.env.example). The backend loads **one file named `.env` in the project root**. Verify Windows did not add a `.txt` extension. Keep keys out of `frontend/`, screenshots, submitted archives, reports, Git and chat. The templates under [docs/examples](docs/examples/README.md) are smaller reference configurations. Copy individual values into the corresponding lines of your private file. The app does not combine templates automatically.

For a local run you can leave the infrastructure fields blank. For Docker Compose make three independent values with a password manager or run the following command three separate times in a private terminal. Each invocation generates 64 hexadecimal characters. Do not run it while sharing your screen.

```powershell
.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
```

|Variable|Where it comes from|How AGAZHI uses it|
|---|---|---|
|`JWT_SECRET`|First random value|Signs login tokens. At least 32 characters. Changing it signs users out.|
|`ADMIN_PASSWORD`|Second random value or a unique password of 12–128 characters|Initial password for `admin` on an empty database. Save it privately. Existing passwords do not change when this line changes.|
|`POSTGRES_PASSWORD`|Third random value|Initial database password for Compose. Hex avoids reserved URL characters. The existing volume retains its credentials.|
|`DATABASE_URL`|Only from your own PostgreSQL administrator if using a separate local database|Leave empty for local SQLite. Compose constructs the internal PostgreSQL address automatically.|

Docker-only users can use a password manager without installing Python. [Installation](docs/INSTALLATION.md) covers a fresh checkout. [Deployment](docs/DEPLOYMENT.md) covers database initialization and restarts.

### 3. Get an AI key and select a model

The **provider** operates the API. The **model ID** selects the model on that API. The **API key** authorizes billable requests for a particular project. The model ID is public. The API key is private.

1. Sign in to the [OpenAI API platform](https://platform.openai.com/). Select the organization that owns the test and create or select a dedicated project such as `AGAZHI-Lab`. Ask the organization owner for access if project controls are unavailable.
2. Check [API billing](https://platform.openai.com/settings/organization/billing/overview) and [usage](https://platform.openai.com/usage). ChatGPT subscriptions and API billing are [managed separately](https://help.openai.com/en/articles/8156019). Confirm available credits or an approved billing method and agree on a small test budget.
3. Open [API keys](https://platform.openai.com/api-keys) in the selected project. Choose **Create new secret key**, give it a recognizable name and select the correct project. If choosing restricted access, allow requests to Chat Completions. Copy the secret when shown. Enter only the secret after `OPENAI_API_KEY=` in your private file. Leave out the word `Bearer`.
4. In the [model catalogue](https://developers.openai.com/api/docs/models), check that the model accepts text, supports **Chat Completions** and supports **Structured Outputs**. Confirm that your project's model settings permit the same ID. Review the [deprecations page](https://developers.openai.com/api/docs/deprecations) before the event.
5. Use the exact API ID. AGAZHI submits a strict JSON schema for a reply or pause decision. A model that only accepts a different endpoint will fail. The configuration below is a suggested first trial, with external processing deliberately disabled.

```dotenv
AI_PROVIDER=openai
AI_MODEL=gpt-5.4-mini
OPENAI_API_KEY=
AI_REQUEST_TIMEOUT=12
AI_MAX_RETRIES=0
ALLOW_EXTERNAL_AI_PROCESSING=false
ENABLE_TEST_MESSAGING=false
```

Fill in the private key, check the data-sharing approval and set **only** `ALLOW_EXTERNAL_AI_PROCESSING=true` for your first Lab test. Zero retries makes initial usage easier to interpret. The main template defaults to one transport retry.

|Choice|When to use it|What to check|
|---|---|---|
|[gpt-5.4-mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)|Suggested first trial for brief product questions|Project access, structured output and response time|
|[gpt-5.4-mini-2026-03-17](https://developers.openai.com/api/docs/models/gpt-5.4-mini)|After testing, if you need a specific snapshot to reproduce the demonstration|Availability of this exact snapshot and its retirement schedule|
|Local rules, no model|Offline extraction, matching, profile views and exports|Turn external AI off. There will be no autonomous Lab reply.|

Only `openai` is recognized. Gemini, Claude, Azure OpenAI, Ollama, OpenRouter and other endpoints would need a backend adapter. Changing `AI_PROVIDER` alone cannot add support. Never paste another vendor's key into `OPENAI_API_KEY`. For project permissions, model evaluation, usage estimates and failure diagnosis, see the [detailed AI setup](docs/API_CONFIGURATION.md).

### 4. Get the messaging credentials

The sender account, participant ID and token serve different purposes. `*_ACCOUNT` identifies the controlled sending resource. `*_PEER` identifies the single consenting test participant. Enter that exact peer ID again in the Conversations screen's **Test account** field. AGAZHI accepts digits for platform IDs. The form requires 2–64 characters.

|Channel|Where to start|What to copy or create|Current application scope|
|---|---|---|---|
|Telegram|[BotFather](https://t.me/BotFather) and [Bot API](https://core.telegram.org/bots/api)|Create a test bot with `/newbot`. Get its token, the bot's `getMe` ID and the tester's private chat ID. Generate your own webhook secret.|Private text only|
|WhatsApp|[Meta apps](https://developers.facebook.com/apps/) → WhatsApp → API Setup|Get the test token, **Phone Number ID**, tester's inbound sender number and app secret. Create a verify token.|Cloud API text|
|Messenger|[Meta apps](https://developers.facebook.com/apps/) → Messenger settings → connected Page|Get a Page token, Page ID, Page-scoped tester ID and app secret. Create a verify token.|Page text adapter|
|Instagram|[Meta apps](https://developers.facebook.com/apps/) → Instagram API with Instagram Login|Get the professional account token and ID, Instagram-scoped tester ID and signing secret. Create a verify token.|Professional account text adapter|
|X|[Developer console](https://console.x.com/) and [authentication guide](https://docs.x.com/fundamentals/authentication/overview)|Leave blank for this dashboard. The transport expects user authorization and two numeric IDs.|Application routing is incomplete|

All three Meta connectors use `GRAPH_VERSION` from your app's API setup or [Graph API Explorer](https://developers.facebook.com/tools/explorer/). Choose the supported version shown for your configured product, including the leading `v`. Each Meta `*_SECRET` is the app's signing secret. You create `*_VERIFY` and enter the same value during callback registration. These values are independent of the API access token.

The [channel setup guide](docs/PLATFORM_INTEGRATIONS.md) walks through the exact environment variables, permissions, initial peer identification, case-sensitive callback paths, safe verification and shutdown. A public HTTPS callback needs separate approved infrastructure. The dashboard's local address alone cannot receive a provider callback.

### 5. Apply changes and prove each stage

For the local launcher, stop the existing process with Ctrl+C and start `.venv\Scripts\python run.py` again. For Compose use the following commands from the project root. The first command validates the configuration without printing expanded secrets.

```powershell
docker compose config --quiet
docker compose up --build --wait
docker compose ps
```

1. Check [application health](http://127.0.0.1:8080/api/health). This checks database reachability only.
2. Sign in, create a synthetic case with a future expiry, choose **Product availability**, then add a **Lab A** participant such as `catalogue-test`. Submit the thread and approve it.
3. With only the AI switch enabled, enter `The blue lamp is available in two sizes.` as an incoming Lab message. Look for a separate **AI** message and the matching controller event. Then try `Correction, only the green lamp is available now.` Check how the next question changes. A pause requires review. A fixed shop response does not establish model access.
4. For a live channel, pause the Lab test, turn AI off, follow the channel guide and verify one inbound event. Only after authorization enable both switches, restart, and test a fresh inbound text. Confirm receipt on the permitted test device and compare the stored message IDs.
5. Pause or complete the test thread, turn both switches off and restart. Revoke temporary tokens and remove test subscriptions when finished. Do not include private configuration in the submission.

**What the dashboard can prove.** “Configured, unverified” and `PENDING_APPROVAL` only indicate that local configuration checks passed. The backend does not validate keys at startup. A failed request, a paused thread or a missing delivery must be investigated before claiming live success. See [troubleshooting](docs/TROUBLESHOOTING.md) and [verification status](verification/FINAL_VERIFICATION_REPORT.md).

## Architecture and tests

React, strict TypeScript, Vite, Tailwind, an adapted shadcn/ui skeleton, Lucide, React Router, Query, React Hook Form, Zod, Recharts and React Flow provide the dashboard. FastAPI, SQLAlchemy, Alembic and PostgreSQL or local SQLite support the application. Playwright drives fixed test sites. ReportLab, CSV and OpenPyXL produce downloads. See [architecture](docs/ARCHITECTURE.md) and [API reference](docs/API_REFERENCE.md).

Use `npm.cmd test --prefix frontend` and run `..\.venv\Scripts\python -m pytest -q` from backend. From the root with shop ports free, `.venv\Scripts\python e2e\demo.py` runs the local workflow and regenerates samples. See [testing](docs/TESTING.md).

## Integration status and boundaries

No live provider has been verified. External messaging and model processing default off. Extraction, comparison and profile assembly use local rules. OpenAI is optional for a restricted product conversation and remains unverified. Use only synthetic records, consenting testers and authorized sites. Read [security](SECURITY.md), [integration setup](docs/API_CONFIGURATION.md), [known limitations](KNOWN_LIMITATIONS.md), [traceability](docs/REQUIREMENTS_TRACEABILITY.md) and [submission inventory](docs/SUBMISSION_CHECKLIST.md).

# AGAZHI configuration and OpenAI operator guide

Use this guide when preparing a new machine, moving from offline testing to model-assisted Lab conversations, or diagnosing a failed turn. [Channel configuration](PLATFORM_INTEGRATIONS.md) covers the separate messaging credentials. The [complete environment template](../.env.example) is the inventory of operator settings.

## 1. Understand the processing modes

|Mode|ALLOW_EXTERNAL_AI_PROCESSING|ENABLE_TEST_MESSAGING|What the application can do|
|---|---|---|---|
|Offline lab|false|false|Run the local shops, record local test messages, identify literal indicators, propose links, review and export.|
|AI lab|true|false|An approved incoming Lab message can trigger a billable model request. A permitted response is saved locally. No messaging connector is enabled.|
|Inbound channel test|false|true|Accept eligible signed or secret-authenticated events for configured peers and store messages. No automatic AI response is scheduled.|
|Supervised integration trial|true|true|An approved incoming platform event can trigger model processing and a permitted API reply. Conditions below still apply.|

The two switches apply to the whole backend. They do not override case approval, thread state, version checks, expiry, owner status, recipient matching or reply limits. An enabled flag alone does not initiate a conversation. Starting the application does not probe the model, register callbacks or contact test users.

**Local analysis is independent of the model.** Extraction uses patterns and labelled fields. Correlation compares supported values. Profiles assemble findings already in the database. The two local shops answer a fixed enquiry. Seeing an extracted email, relationship, profile, shop reply or PDF does not indicate that OpenAI ran.

## 2. Create a private file and understand precedence

The canonical file is `.env` in the same directory as `compose.yaml` and `run.py`. Use [the root example](../.env.example) or consult the [smaller examples](examples/README.md). On a new Windows machine, complete [installation](INSTALLATION.md) first.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
Get-Item -Force -LiteralPath .env | Select-Object Name, Length, LastWriteTime
notepad.exe .env
```

Save as UTF-8 with the exact name `.env`. In Explorer enable file-name extensions if you see a text file ending in `.txt`. Use one assignment per variable, preserving capitals. Put explanatory comments on separate lines. Empty fields should remain empty. Avoid example text like `your_api_key_here` because a nonempty string may pass the local presence check.

- **Local process.** [schema_v1.py](../backend/schema_v1.py) loads the root file with python-dotenv. Existing environment variables take precedence. Starting a new process in the same PowerShell window may retain values previously set there. Use a clean shell or remove only the stale variable you intentionally set.
- **Compose.** [compose.yaml](../compose.yaml) passes the root file to the backend. Its explicit environment section sets the internal database URL, shop network and bootstrap secrets. Shell interpolation can affect the three required secrets. Review [Docker's environment interpolation guide](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/). An alternative CLI environment file alone does not change the backend service's declared `env_file` path.
- **Browser.** The React application receives readiness indicators. All provider credentials belong on the server. Never prefix credentials with `VITE_`, place them in a client build, include them in browser requests or paste them into a case.
- **After edits.** Stop and relaunch `run.py`. For Compose use `docker compose config --quiet` followed by `docker compose up -d --force-recreate backend` for a credential change on a running stack. If the proxy returns 502 after a container address change, recreate the frontend as well. Use `docker compose up --build --wait` for initial startup or source changes. A plain container restart can preserve the old environment.

To check for unexpected shell overrides without printing their values, run this command from the project directory.

```powershell
Get-ChildItem Env: |
    Where-Object Name -Match '^(AI_|OPENAI_|ALLOW_EXTERNAL_AI_PROCESSING$|ENABLE_TEST_MESSAGING$|GRAPH_VERSION$|TELEGRAM_|WHATSAPP_|MESSENGER_|INSTAGRAM_|X_|DATABASE_URL$|JWT_SECRET$|ADMIN_PASSWORD$|POSTGRES_PASSWORD$)' |
    Select-Object -ExpandProperty Name
```

## 3. Infrastructure values are generated locally

No AI vendor or messaging platform supplies these credentials. Use a password manager or, in a private terminal, run `.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"` once for each independent secret. Each command prints a fresh secret to that terminal. Keep recordings and screen sharing off.

|Setting|Local launcher|Docker Compose|Change impact|
|---|---|---|---|
|`JWT_SECRET`|Blank generates a random signing value on every launch. Explicit values must have at least 32 characters.|Required. Prefer 64 random hex characters.|Previously signed sessions fail after rotation. Sign in again.|
|`ADMIN_PASSWORD`|Blank prompts during first initialization. Username is `admin`.|Required on startup. Use 12–128 characters.|Only initializes a database with no users. It cannot reset an existing password.|
|`POSTGRES_PASSWORD`|Unused by the default SQLite launcher.|Required. Generate independently. Hex avoids URL interpolation and escaping problems.|Applied to a new PostgreSQL volume. Changing the variable alone can break authentication to an existing volume.|
|`DATABASE_URL`|Empty selects SQLite. With `run.py`, the database is `backend/agazhi.db`.|Set internally using service `db`, database `agazhi` and user `agazhi`.|A different database can appear empty. Verify the intended connection before initializing another admin.|
|`SHOP_NETWORK`|Leave unset to use the two loopback shops.|Internally set to `compose`.|Changes how the browser locates the fixed test servers. It is not an arbitrary URL setting.|

For an independent PostgreSQL instance obtain the database host, port, database name, username and password from its administrator. Use the SQLAlchemy driver prefix `postgresql+psycopg://`. The expected shape is `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. URL-encode reserved characters inside credential components and follow the database owner's TLS policy. A connection URL contains a password. Keep it private.

## 4. Select an AI provider

[agents.py](../backend/agents.py) implements a direct HTTPS request to `https://api.openai.com/v1/chat/completions` through HTTPX. It sends a bearer-authenticated request and asks for strict structured output. The provider check is case sensitive.

|Option|Configuration|Practical consequence|
|---|---|---|
|OpenAI API|`AI_PROVIDER=openai`|The sole implemented external provider. Requires model access and a private project key.|
|Offline exercises|`ALLOW_EXTERNAL_AI_PROCESSING=false`|No external model request. You can still run the local evidence and review workflow.|
|Gemini, Anthropic, Azure OpenAI, local inference or other gateways|No supported setting in this release|Would require an adapter, separate authentication and equivalent output and authorization tests.|

The current adapter ignores `OPENAI_BASE_URL`, `GEMINI_API_KEY`, organization IDs and arbitrary provider-specific environment variables. A different provider's API key cannot be used with this adapter. A paid ChatGPT plan is separate from [OpenAI API billing](https://help.openai.com/en/articles/8156019).

## 5. Provision an OpenAI project and key

### Select the owner and budget

1. Sign in at [platform.openai.com](https://platform.openai.com/). Check the organization selector before creating anything. In a team, confirm who is responsible for access, charges and revocation.
2. Open [project settings](https://platform.openai.com/settings/organization/projects). Select an approved project or ask an organization owner to create a dedicated project, for example `AGAZHI-Lab`. A project separates usage and access from unrelated work. Grant only the necessary team members access. See [OpenAI project administration](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform).
3. Check [billing](https://platform.openai.com/settings/organization/billing/overview). Confirm an approved payment method or usable API credits. Check project model permissions, rate limits, spend controls and who receives alerts. If you can see usage but cannot edit billing or limits, request help from the organization owner.
4. Review the [current pricing table](https://openai.com/api/pricing/) for the exact model and service tier. Decide how many turns are authorized. AGAZHI's reply limit controls conversation output. It is not a monetary ceiling. Invalid outputs, interrupted requests and transport retries may still consume usage.
5. Review the [provider's data controls](https://developers.openai.com/api/docs/guides/your-data) with the project owner. Use only authorized synthetic records. An API key does not confer permission to transmit case data.

### Create a project credential

1. Keep the intended project selected and open [API keys](https://platform.openai.com/api-keys). The [key location guide](https://help.openai.com/en/articles/4936850-where-do-i-find-my-openai-api-key) explains where the secret is managed.
2. Choose **Create new secret key**. Use a descriptive name such as `agazhi-lab-backend`. Prefer a dedicated project credential. If a team uses service accounts, ask its administrator to provision an approved project service account.
3. Choose the narrowest permission profile that permits creating Chat Completions. For a restricted key, check write access to `POST /v1/chat/completions` and any project model restrictions. The runtime does not call the model-list endpoint or require file or administration permissions.
4. Copy the secret when it is displayed and store it in the team's approved secret store. Set `OPENAI_API_KEY` in the private file. Enter the raw secret with no surrounding explanatory text. The application adds the authorization scheme itself.
5. Keep the project name, key label, owner and planned revocation date in the handover. Omit the actual key. If the secret is lost, revoke the unused credential and create a replacement.

## 6. Choose a model that fits the adapter

**Suggested first trial — `gpt-5.4-mini`.** The official [model card](https://developers.openai.com/api/docs/models/gpt-5.4-mini) lists the Chat Completions endpoint and Structured Outputs. This application asks for a short text decision, so start with a small model before paying for a larger option. Availability in your project and acceptance by the actual API remain unverified.

|Choice|Use case|Decision rule|
|---|---|---|
|`gpt-5.4-mini`|Initial synthetic tests|Try the alias when it appears in your permitted models. Measure accepted responses, latency and usage.|
|`gpt-5.4-mini-2026-03-17`|Repeatable demonstration|Use the dated snapshot only if your project still supports it and you have retested the scenario with that ID.|
|Another project-approved model|The first model is unavailable or fails the scenario|Check the four compatibility conditions below, run the same test and compare results. No automatic fallback occurs.|

### Four compatibility checks

1. Find the exact ID in the [API model catalogue](https://developers.openai.com/api/docs/models). Copy the API identifier without quotes, display labels, URL prefixes or extra spaces.
2. Confirm text input and output and **Chat Completions** under supported endpoints. A Responses-only deployment cannot accept this application's request.
3. Confirm **Structured Outputs** and strict JSON Schema support. A model capable of ordinary JSON text alone may still reject this request. See the [structured output guide](https://developers.openai.com/api/docs/guides/structured-outputs).
4. Check active project permissions and [deprecation notices](https://developers.openai.com/api/docs/deprecations). A public documentation entry does not guarantee account access. If a project administrator removed the model, use an approved alternative and retest.

### Configuration to evaluate

Start from [openai.env.example](examples/openai.env.example). Fill the key privately. The following fragment deliberately leaves the key empty and switches off.

```dotenv
AI_PROVIDER=openai
AI_MODEL=gpt-5.4-mini
OPENAI_API_KEY=
AI_REQUEST_TIMEOUT=12
AI_MAX_RETRIES=0
ALLOW_EXTERNAL_AI_PROCESSING=false
ENABLE_TEST_MESSAGING=false
```

|Setting|Accepted input|How to choose|
|---|---|---|
|`AI_PROVIDER`|Exact lowercase `openai`|Only this value passes the provider check.|
|`AI_MODEL`|Exact nonempty model ID|Start with the suggested alias only after checking project access.|
|`OPENAI_API_KEY`|Private project secret|No ChatGPT login, project ID, bearer prefix or platform token.|
|`AI_REQUEST_TIMEOUT`|Integer seconds, applied within 1–30, default 12|HTTPX operation timeout. It is not a total deadline across retries. An empty or noninteger value can lead to a paused turn.|
|`AI_MAX_RETRIES`|Integer 0–2, default 1|Zero means one attempt. One means up to two attempts. Two means up to three. Only transport exceptions trigger this retry loop.|
|`ALLOW_EXTERNAL_AI_PROCESSING`|Exact lowercase `true` or `false`|Enable only after data-sharing approval. `True`, `yes` and `1` do not enable it.|
|`ENABLE_TEST_MESSAGING`|Exact lowercase `true` or `false`|Keep false for a model-only evaluation.|

### Cost planning

Use the current quoted rates per million tokens. For ordinary uncached text, approximate the charge as `(input tokens × input rate + billed output tokens × output rate) / 1,000,000`. For example, if ten turns average 600 input and 80 billed output tokens each, use 6,000 and 800 in that formula. These counts illustrate the calculation. They are not measurements of this application. Check [usage](https://platform.openai.com/usage) for actual consumption and account for any additional billing categories. The system instructions, schema and rolling conversation history contribute to request size.

## 7. Verify the model without contacting a messaging participant

1. Leave messaging off. Confirm the selected project key, provider and model are populated. Enable external AI only for an approved synthetic trial. Restart the backend.
2. In the overview, check the AI indicator. **Configured, unverified** means the switch, provider name, model string and key string passed presence checks. No model request has proven authentication yet.
3. Create a fresh synthetic case with a unique reference, a future expiry, objective **Product availability**, and a reply limit of three. Add Lab A participant `model-test`, confirm consent, submit, approve and confirm the state is ACTIVE with manual control off.
4. Record an incoming message such as `The blue lamp is in stock in two sizes.` Wait for the background decision. Inspect the complete thread. A separate message labelled AI and the corresponding recorded reply event are the relevant local evidence. A 200 response to recording the incoming text alone is insufficient.
5. If the first turn succeeded, enter `The blue version sold out. Only the green version remains.` Check that the follow-up reflects the changed situation without repeating the previous question. Record the actual result. A pause is a valid control outcome but does not demonstrate autonomous adaptation.
6. Pause the thread. Check that new automated work cannot resume until authorized. Compare the case timeline with the API project's usage, allowing for reporting delay. Record the model ID, project label, time and outcome without exposing credentials.
7. Before moving to platform trials, turn AI off, restart and confirm the indicator. The [messaging guide](PLATFORM_INTEGRATIONS.md) describes the separate inbound test.

### What is sent and why a reply may stop

The model receives a system instruction, the approved objective and at most twelve recent message bodies after filtering. Recognized indicators are replaced and long digit sequences are masked. This filtering is incomplete. Avoid real data even in previous messages. Sensitive or instruction-like terms can stop a turn before the provider call. A detected contradiction can pause the thread separately.

The model must return a decision with `action` equal to `reply` or `pause` and a string `response`. A proposed question must pass a narrow vocabulary, format and repetition check. The controller rechecks the active scope, manual flag, revision and latest message before recording or sending. A valid key can therefore coexist with a paused thread. Model failures are intentionally summarized in the UI. Exact provider error details may only be available through an authorized provider console.

## 8. Diagnose a failed trial

|Symptom|Most useful next check|
|---|---|
|AI unavailable|Check exact flag spelling, project-root filename, process overrides and the lowercase provider. Recreate the backend after editing.|
|Configured but no request|Check thread approval, expiry, takeover, reply cap, concurrent newer messages, a recent blocked term and whether you selected a Lab instead of a shop.|
|Provider reports 400|Check the model card for Chat Completions and strict JSON Schema support. Do not disable validation to obtain a response.|
|Provider reports 401|Check the selected project, secret revocation and accidental prefixes. Replace a compromised key.|
|Provider reports 403 or model unavailable|Ask the owner to check model access and endpoint permissions. Confirm exact ID and deprecation status.|
|Provider reports 429|Distinguish exhausted billing allowance from a temporary rate limit. Stop the trial and check the project's usage and limit controls.|
|Timeout or transport error|Check approved network access and TLS. Try a controlled test with no retries. Increase the timeout within the supported range only if justified.|
|Thread pauses after an attempted turn|Review the preceding context, allowed question format, model permissions and provider status. A blocked phrase can remain in recent history. Use a fresh, independently approved synthetic case for a new scenario.|
|AI message logged but no external receipt|Lab replies stay local. For an external channel compare API acceptance and actual recipient observation separately.|

## 9. Rotate or remove access

Pause active threads before changes. Disable both switches and recreate the backend. Revoke a compromised credential at its issuer immediately. Issue a replacement scoped to the correct project, update the private configuration and repeat the isolated Lab test. Check usage for unexpected activity and remove obsolete keys. If a credential entered a commit, recording or export, deleting the visible text is insufficient. Revoke it and follow the organization's incident procedure.

For ordinary shutdown, detach test webhooks, disable switches, revoke temporary tokens and retain only approved redacted evidence. Keep the model ID and outcome in the test record. Never store an API key in audit remarks.

# AGAZHI AI verification report

**Disposition — locally demonstrable, incomplete for official live evaluation.**

The final regression runs used synthetic test data. No external provider credentials were supplied or exercised.

|Check|Passed|Failed|Skipped|Evidence in verification/|
|---|---:|---:|---:|---|
|Backend pytest|18|0|0|backend.log|
|Frontend Vitest|3|0|0|frontend.log|
|Browser stop conditions|4|0|0|boundaries.log|
|Playwright dashboard workflow|1|0|0|e2e.log and overview.png|
|Local launcher with SQLite restart|1|0|0|startup.log|
|Local launcher with PostgreSQL restart|1|0|0|postgres.log|
|Compose deployment and two shop exchanges|1|0|0|compose.log and compose-smoke.json|

Coverage measured 89% of statements across main, agents, connectors and reports. This excludes browser code, migration code and the frontend. No live acceptance trials were executed. They are external gates outside the automated test counts.

The Vite build and strict type check passed. Vite warned about the large bundle and dependency module directives. The Python test client reported an HTTPX deprecation and pytest-asyncio warned about its future fixture default. The dependency check reported no broken requirements.

## Deployment and evidence

Revision 001 created the application schema. Restart trials recovered an existing case from both databases. The local dashboard test used compiled React with FastAPI and Edge. It recorded ten messages, reviewed a shared value, verified the audit trail, exercised both layouts of both shops and opened all four download formats. The evidence utility accepted the sample ZIP and the backend suite rejected a changed member. The five sample PDF pages were rendered for inspection.

The first Compose attempt failed on a missing libatomic library. The rebuilt image includes it. All five containers became healthy, then a separate HTTP check authenticated, submitted two approved shop enquiries and recovered four messages from PostgreSQL. The verification project was stopped. Its isolated test volume remains separate from normal startup. The final local product-link preflight check was added after the Compose build began. The final browser tests ran on the workspace code. Rebuild for deployment.

Earlier failures included a denied reviewer action returning an ambiguous status, a temporary database held open during teardown, a route change error, overlapping report pages and a SQLite lock during shop navigation. Subsequent regression runs passed after corrections. The storefront now validates product destinations before clicking and rechecks the scope before submitting.

## Security and live gates

Tests covered password hashing, assignment isolation, disabled accounts, expiry, limits, stale reply cancellation, takeover, duplicate events, signature handling, denied recipients, bounded retries, model output checks, spreadsheet escaping, archive alteration, CAPTCHA, password forms and disallowed navigation. Telegram, WhatsApp and model fixtures establish local contract behavior only. A simulated provider response does not establish deliverability. See [limitations](../KNOWN_LIMITATIONS.md) for excluded cases and [provider procedure](../docs/PLATFORM_INTEGRATIONS.md) for the two genuine demonstrations still required.

## Requirements

The [matrix](../docs/REQUIREMENTS_TRACEABILITY.md) maps A, B(a–n), 17 output fields, ten conditions, six demonstrations and nine submission items. Of 57 entries, 24 are VERIFIED for their stated scope, 23 IMPLEMENTED_NOT_LIVE_VERIFIED including partial implementations, seven BLOCKED_BY_CREDENTIALS, two BLOCKED_BY_PERMISSIONS and one NOT_IMPLEMENTED. This is a row count, not a percentage of functional completion. Autonomous model behavior, full platform coverage, delivery handling and live evidence remain outstanding. See [machine-readable records](requirements-status.json).

## Executed verification commands

The following are the substantive commands, excluding log redirection. The two launcher tests used a disposable SQLite file and a temporary PostgreSQL 17 container respectively. The PostgreSQL run supplied DISPOSABLE_POSTGRES_URL only for that process. Compose used fresh random process variables for the three required secrets. Do not reuse the verification project with a different database password.

```powershell
Set-Location backend
../.venv/Scripts/python -m alembic upgrade head
../.venv/Scripts/python -m pytest -q --tb=short --cov=main --cov=agents --cov=reports --cov=connectors
Set-Location ../frontend
npm.cmd test
npm.cmd run build
Set-Location ..
.venv/Scripts/python -m pip check
.venv/Scripts/python -m pytest -q --tb=short e2e/test_shop_boundaries.py
.venv/Scripts/python -u e2e/demo.py
.venv/Scripts/python backend/reports.py samples/example.zip
.venv/Scripts/python e2e/startup.py
docker run --rm -d -p 127.0.0.1:55438:5432 -e POSTGRES_PASSWORD postgres:17-alpine
.venv/Scripts/python e2e/startup.py
docker compose -p agazhi_verify config --quiet
docker compose -p agazhi_verify up --build --wait --wait-timeout 120
docker compose -p agazhi_verify ps
.venv/Scripts/python e2e/compose.py
docker compose -p agazhi_verify stop
```

The temporary PostgreSQL container was stopped and automatically removed. For normal operation follow [installation](../docs/INSTALLATION.md) or [deployment](../docs/DEPLOYMENT.md).

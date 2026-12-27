# Reproduction

Use an isolated environment with external integrations disabled. Run from the repository root after installation.

```powershell
Set-Location backend
..\.venv\Scripts\python -m pytest -q --tb=short --cov=main --cov=agents --cov=reports --cov=connectors
Set-Location ..
npm.cmd test --prefix frontend
npm.cmd run build --prefix frontend
.venv\Scripts\python e2e\demo.py
```

Backend tests use a temporary SQLite file and require the checked-in samples/example.zip pagination fixture. Frontend tests use jsdom and fixture HTTP responses. Browser tests use the compiled UI, real local HTTP servers, an isolated Edge context and no external model. The runner writes samples and a screenshot. Test fixtures never establish real delivery. Read [results](TEST_RESULTS.md) and the [verification report](../verification/FINAL_VERIFICATION_REPORT.md) for uncovered scenarios.

Run `.venv\Scripts\python -m pytest -q e2e/test_shop_boundaries.py` with shop ports free for the browser stop conditions. Use `.venv\Scripts\python e2e/startup.py` to check launch and restart against a temporary SQLite database. DISPOSABLE_POSTGRES_URL is a test-only override for a fresh disposable PostgreSQL instance. It must never point at an existing operational database.

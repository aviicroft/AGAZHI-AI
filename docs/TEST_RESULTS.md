# Test results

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

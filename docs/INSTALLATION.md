# Local installation

Use Python 3.12 and Node 24. Run the following from the repository root in PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
.venv\Scripts\python run.py
```

On Windows the shop runner uses installed Edge. On Linux use the virtual environment's bin/python and run `python -m playwright install --with-deps chromium`. The launcher runs Alembic, prompts for the first admin password and serves the compiled dashboard at http://127.0.0.1:8080 and shops on 8101 and 8102. Stop with Ctrl+C. Restart from the same checkout to reopen backend/agazhi.db. No external credentials are needed.

To use PostgreSQL locally set DATABASE_URL to a psycopg SQLAlchemy URL for a dedicated, empty database before launch. Never run a migration against an unrelated database.

## When to configure credentials

The first startup can stay offline. Once sign-in works, use the [configuration guide](API_CONFIGURATION.md) to prepare the private root file. Choose the [OpenAI worksheet](examples/openai.env.example) for a synthetic model trial. For an authorized channel follow [platform setup](PLATFORM_INTEGRATIONS.md). The launcher reads configuration at startup. Stop it before switching between local operation and Compose because both use the same ports.

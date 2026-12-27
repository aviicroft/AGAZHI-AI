# Deployment and recovery

Copy .env.example to .env. Generate independent high-entropy alphanumeric values for POSTGRES_PASSWORD, JWT_SECRET and ADMIN_PASSWORD. Use at least 32 characters for each. Keep .env private. Run `docker compose config --quiet`, then `docker compose up --build --wait`. Check `docker compose ps` and http://127.0.0.1:8080/api/health. The frontend proxies API traffic and WebSocket upgrades to FastAPI. Only loopback ports 8080, 8101 and 8102 are published.

The backend applies revision 001 before provisioning admin on an empty database. Changing initialization variables does not rotate existing passwords. Back up the records volume with PostgreSQL tools before schema changes. Restore into a separate environment and compare row counts and archived export hashes. Use `docker compose down` to stop while retaining the volume. Omit volume removal flags. Do not expose the dashboard directly to the internet. A test webhook deployment needs separately managed HTTPS ingress restricted to the approved hook route. See the verification report for tested environments.

## Operator configuration

Use [the Compose worksheet](examples/compose.env.example) to identify the required infrastructure variables. Read [the configuration guide](API_CONFIGURATION.md) before adding provider tokens. The backend service reads the root file. Keep live values out of image build arguments and frontend environment variables. Use `docker compose config --quiet` to check syntax without printing rendered credentials. Do not post unredacted Compose configuration or container inspection output in tickets.

Recreate the backend after changes. When deploying a permitted webhook, follow [channel-specific ingress requirements](PLATFORM_INTEGRATIONS.md) and check the selected callback separately from dashboard health.

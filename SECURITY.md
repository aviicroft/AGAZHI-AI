# Security scope

Run on an isolated test host. Use only synthetic scenarios and consenting test peers. Never contact real suspects. Do not expose development services, databases or the dashboard publicly. Block outbound traffic except for approved providers when explicitly required. Avoid recording URLs containing tokens. Store .env outside version control and restrict access to downloads.

The backend checks bearer sessions, role, assignment, scope, expiry, revision and recipient. Revalidate provider grants and test consent separately. The application cannot independently prove consent. Never use bank credentials, real personal data, secrets or OTPs as test messages.

Database administrators and host operators can access or change records. No encrypted evidence store, immutable retention, network rate limiter, MFA or independent audit service is included. Use protected storage, TLS, separate test accounts and least privilege. Disable integration switches after each exercise. In an incident isolate ingress, pause threads, revoke affected provider grants, rotate secrets and preserve an independently controlled audit copy. Do not share unredacted payloads in issue reports.

See [security architecture](docs/SECURITY_ARCHITECTURE.md), [privacy](docs/PRIVACY_AND_DATA_HANDLING.md) and [evidence preservation](docs/EVIDENCE_PRESERVATION.md).

# Storage model

Revision 001 uses UUID strings, indexed foreign keys, UTC ISO timestamps and JSON for scope, original payloads and event details. SQLite serializes transactions with BEGIN IMMEDIATE. PostgreSQL uses case row locks for transitions. Messages have a unique external key when provided. A null key denotes a local record. Roles reside on users. Profiles are projections. Separate normalized attachment, profile, settings and platform-account tables are absent.

```mermaid
erDiagram
 users ||--o{ cases : owns
 users o|--o{ cases : reviews
 cases ||--o{ threads : permits
 threads ||--o{ messages : contains
 messages ||--o{ findings : supports
 messages o|--o{ findings : corroborates
 cases o|--o{ events : records
```

Keep schema_v1 immutable for subsequent migrations. Add a new Alembic revision for changes. The initial downgrade drops application tables and destroys their contents.

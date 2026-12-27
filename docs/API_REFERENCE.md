# HTTP and WebSocket reference

All application routes below have prefix /api. Send JSON and Authorization Bearer tokens except for login and health. Login returns a token lasting one hour. Request schemas are defined in backend/main.py. A failed request returns a detail field. Case access failures can return 404 to conceal existence.

|Method|Route|Purpose|
|---|---|---|
|POST|/login|name and password|
|GET|/health|Database availability|
|GET|/home|User, assigned cases and runtime settings|
|POST|/users, /users/{id}/toggle|Provision or toggle access as admin|
|POST|/cases|Create with Scope|
|GET, PUT|/cases/{id}|Read snapshot or replace scope|
|POST|/cases/{id}/threads|platform, account, consent|
|POST|/threads/{id}/control/{action}|submit, approve, takeover, pause, resume or complete|
|POST|/threads/{id}/messages|Local body and optional manual flag|
|POST|/threads/{id}/shop?alternate=true|Run a local shop enquiry|
|POST|/findings/{id}|status and remark|
|POST|/cases/{id}/export/{format}|pdf, csv, xlsx or zip|
|WS|/updates|Token as first frame then ping every five seconds|

GET /hooks/{platform} handles Meta validation. POST accepts authenticated single-message events. Platform names are case sensitive. No X webhook is registered for use. Avoid logging webhook query strings.

GET /api/cases/{id}/matches returns exact matches in cases currently accessible to the caller. POST /api/cases/{id}/matches/{pair} records a status and remark after checking both assignments. Cross-case decisions remain separate from single-case exports.

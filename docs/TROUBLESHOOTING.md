# Troubleshooting

If the dashboard does not load, build frontend/dist and confirm ports 8080, 8101 and 8102 are available. Check /api/health before login. A 401 requires a new session. A hidden case or 404 usually means that the user has no assignment. A 409 requires checking scope expiry, thread state and reply limits. A 422 indicates invalid fields or an unsupported event.

For failed shop runs confirm Edge on Windows or Playwright Chromium on Linux. Start a new approved thread after fixing the problem. For denied webhook calls check the peer, sender, account, timestamp, signature and single active route. Do not retry by weakening checks. If Compose reports a missing engine, start Docker Desktop and confirm Linux containers are available.

## Identify which layer failed

|Observation|Where to look|
|---|---|
|No local login after editing configuration|Check which database the launcher opened and whether admin was already initialized. See [infrastructure variables](API_CONFIGURATION.md).|
|A key was entered but AI stays unavailable|Check exact flag values and process overrides in [AI configuration](API_CONFIGURATION.md).|
|An approved thread pauses on a model turn|Use the isolated Lab procedure and provider error table in [the AI guide](API_CONFIGURATION.md).|
|A Meta callback verifies but messages fail|Check POST signing, subscriptions and peer identity in [the channel guide](PLATFORM_INTEGRATIONS.md).|
|The bot receives no updates|Verify the active callback, private chat ID and subscription using [Telegram setup](PLATFORM_INTEGRATIONS.md).|
|X is absent from Conversations|This release has no X application route. See [limitations](../KNOWN_LIMITATIONS.md).|

When requesting help, provide only the channel name, redacted status, timestamp and test step. Avoid screenshots of the environment file and API dashboards that display secrets.

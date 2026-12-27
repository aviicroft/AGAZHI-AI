# AGAZHI AI — Connector Documentation

AGAZHI AI reports every connector's real status honestly:
- **`CONNECTED`**: Required credentials are present AND a live API connectivity check succeeded.
- **`RESTRICTED`**: Operational within sandbox, allowlist, or authorized test-site boundaries.
- **`PENDING_APPROVAL`**: Credentials or platform App Review permissions are missing.
- **`ERROR`**: Credentials are configured, but the live connectivity probe or send failed.

| Platform | Implementation | Required Env Vars / Access | Default Status (No Creds) | Permissions / Outstanding Requirements |
| --- | --- | --- | --- | --- |
| **Telegram** | Bot API `getMe` / `sendMessage` + `/api/webhooks/telegram` | `TELEGRAM_BOT_TOKEN` (optional: `TELEGRAM_WEBHOOK_SECRET`, `TELEGRAM_ALLOWED_CHAT_IDS`) | `PENDING_APPROVAL` | Create consenting test bot via `@BotFather`; configure HTTPS webhook for live inbound messages; call `POST /api/connectors/telegram/test` to verify. |
| **WhatsApp** | Meta Graph API `v19.0` + `/api/webhooks/whatsapp` (GET verify + POST receive) | `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN` (optional: `WHATSAPP_APP_SECRET`) | `PENDING_APPROVAL` | Meta Developer App with WhatsApp Cloud API sandbox/test numbers; `WHATSAPP_SANDBOX_MODE=true` reports `RESTRICTED` even when verified. Production messaging requires Meta Business verification. |
| **Messenger** | Meta Graph webhook parser + connector stub (`messenger_connector.py`) | `MESSENGER_PAGE_ACCESS_TOKEN`, `MESSENGER_APP_REVIEW_APPROVED=true` | `PENDING_APPROVAL` | Requires Meta App Review approval for `pages_messaging` permission and a verified Facebook Page. |
| **Instagram** | Instagram Messaging webhook parser + connector stub (`instagram_connector.py`) | `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_APP_REVIEW_APPROVED=true` | `PENDING_APPROVAL` | Requires Meta App Review approval for `instagram_manage_messages` and connected Instagram Business account. |
| **X (Twitter)** | X DM event parser + connector stub (`x_connector.py`) | `X_BEARER_TOKEN`, `X_ACCESS_TOKEN`, `X_DM_ACCESS_APPROVED=true` | `PENDING_APPROVAL` | Requires elevated X developer tier approval with Direct Message read/write OAuth scopes. |
| **E-Commerce** | Playwright generic chat/form detector (`ecommerce_connector.py`) | `ECOMMERCE_APPROVED_URLS` | `RESTRICTED` | Strictly restricted to authorized URLs (defaults to local `/test-sites/shop-alpha` and `/test-sites/shop-beta`). Stops immediately on CAPTCHA or login walls; never bypasses security controls. |

## Setup Commands
- **Telegram Webhook** (using HTTPS tunnel such as Cloudflare Tunnel / ngrok):
  ```bash
  curl -X POST "https://api.telegram.org/bot<TOKEN>/setWebhook" \
    -d "url=https://<YOUR_DOMAIN>/api/webhooks/telegram" \
    -d "secret_token=<TELEGRAM_WEBHOOK_SECRET>"
  ```
- **WhatsApp Webhook**: Register `https://<YOUR_DOMAIN>/api/webhooks/whatsapp` in the Meta App Dashboard using the exact `WHATSAPP_VERIFY_TOKEN` value. Subscribe to the `messages` field.
- **Playwright Chromium**:
  ```bash
  playwright install chromium
  ```

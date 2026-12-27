# Messaging credentials and live test procedures

Use this guide with the [root template](../.env.example), [example files](examples/README.md) and [OpenAI guide](API_CONFIGURATION.md). These instructions describe the code in [connectors.py](../backend/connectors.py) and [main.py](../backend/main.py). None of the external accounts has been live-verified for this build. Provider menus and permissions can vary by product, app type, account region and review status.

## 1. Choose the test channel

|Channel|What you control|Who initiates the test|Provider evidence still needed|
|---|---|---|---|
|Telegram|Dedicated test bot|Consenting human in a private bot chat|Live webhook, authorized model response and receipt|
|WhatsApp|Cloud API test sender and registered recipient|Consenting verified tester|Live subscription, permitted reply and receipt|
|Messenger|Authorized Facebook Page|Approved Page messaging tester|Token, permissions and live message exchange|
|Instagram|Authorized professional test account using Instagram Login|Approved participant in an existing conversation|Matching login flow, scoped IDs, permissions and live exchange|
|X|Separately authorized user account|No in-app route|Transport compatibility and routing still require engineering|

For the planned demonstration, test Telegram and WhatsApp independently. You can run every offline workflow without any of these credentials. A developer account alone does not authorize contacting other users.

```mermaid
flowchart LR
 Provider --> HTTPS --> Verification --> PeerFilter --> ActiveThread
 ActiveThread --> DuplicateCheck --> OriginalMessage --> LocalRules
 OriginalMessage -. opt in .-> Model --> Decision --> Authorization
 Authorization --> Adapter --> Provider
```

## 2. Prepare the callback and account boundaries

### Values that look similar but serve different roles

|Suffix|What it means|Source|
|---|---|---|
|`_TOKEN`|Authorizes outgoing API calls as the controlled sender|BotFather, a connected Page, a Meta test app or an authorized user grant|
|`_ACCOUNT`|Numeric ID of the controlled bot, phone-number resource, Page or professional account|Official account settings or a verified provider response|
|`_PEER`|Single consenting participant allowed for this channel|Authorized test event for the exact same sender resource|
|`_SECRET` on Telegram|Secret header value for incoming updates|Generate locally and pass as `secret_token` during webhook registration|
|`_SECRET` on Meta|App secret used to validate the original webhook body|Settings of the app signing the events|
|`_VERIFY` on Meta|Shared value used to answer the callback registration challenge|Generate locally, then enter it in both the private file and provider dashboard|
|`GRAPH_VERSION`|Common Graph API version used to build Meta send URLs|Supported version selected for the authorized app and product|

Use numeric account and peer strings exactly as supplied. Do not convert them to spreadsheet numbers, abbreviate them or strip leading digits. The application requires numeric platform values and a participant string of 2–64 characters. An @handle, application ID, public profile URL and phone-number resource ID are distinct concepts.

### HTTPS ingress

The local launcher and Compose bind the dashboard to loopback. A remote platform cannot deliver to `localhost` or `127.0.0.1`. Arrange an organization-approved HTTPS endpoint with a valid certificate. Forward **only the intended callback path** to the running application. The URLs below are documentation placeholders using a reserved example domain. Replace the hostname with the authorized host.

|Register this URL with its provider|Methods to forward|
|---|---|
|`https://hooks.example.org/hooks/Telegram`|POST|
|`https://hooks.example.org/hooks/WhatsApp`|GET and POST|
|`https://hooks.example.org/hooks/Messenger`|GET and POST|
|`https://hooks.example.org/hooks/Instagram`|GET and POST|

Paths are case sensitive. No `/api` prefix belongs on them. Keep the dashboard, `/api`, database, test shops and unrelated callbacks private. Preserve the original request bytes and authentication headers. For Meta, preserve the challenge query parameters while suppressing query strings in logs. Avoid third-party request bins, shared debugging proxies and public payload capture tools.

**Bootstrap constraint.** The application checks the allowlisted peer before admitting an event. The Meta registration challenge also requires a fully populated connector, including the peer. Obtain IDs through an existing authorized test setup or provider test console first. If the console provides only sample data, ask the authorized app administrator for a real consenting test event from that resource. Never use a fabricated peer, accept arbitrary senders, or turn off signature checks to discover an ID. If you cannot obtain the scoped ID, the channel remains blocked.

### Local secret generation

Generate each Telegram webhook secret and each Meta verification token independently. A 64-character hexadecimal value fits the application's Telegram minimum and uses URL-safe characters. Use a password manager or run this command privately once per value.

```powershell
.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
```

Store the result immediately. Never use this command to invent a provider-issued credential. App secrets and access tokens must come from the account owner or issuer.

## 3. Telegram private bot

**Official references** · [Official bot tutorial](https://core.telegram.org/bots/tutorial) · [BotFather](https://t.me/BotFather) · [getMe](https://core.telegram.org/bots/api#getme) · [getUpdates](https://core.telegram.org/bots/api#getupdates) · [setWebhook](https://core.telegram.org/bots/api#setwebhook) · [getWebhookInfo](https://core.telegram.org/bots/api#getwebhookinfo).

### Create and identify the bot

1. In Telegram open the official **@BotFather** account through the link above. Use `/newbot`, choose an identifiable test name and follow the username instructions. Use a dedicated bot so callback registration cannot redirect another application's traffic.
2. Copy the full token, including the colon, to `TELEGRAM_TOKEN`. If the token was shared accidentally, revoke and regenerate it through BotFather before continuing.
3. Use an approved private API client to call Bot API method `getMe` for that bot. Confirm the returned bot username and copy `result.id` to `TELEGRAM_ACCOUNT`. The backend checks that this field is numeric. It does not call `getMe` itself or bind the returned ID to the token for you.
4. Ask the consenting tester to open that bot directly, select Start and send a unique harmless product description. The bot must receive a private message from a human participant.
5. For a new bot without a webhook, inspect the approved update using `getUpdates` in a private API client. Locate the intended message and confirm `message.chat.type` is `private`. The two numeric values `message.chat.id` and `message.from.id` must be equal. Use that value as `TELEGRAM_PEER`. Do not use `update_id`, `message_id`, a group ID or the bot's own ID.
6. If a webhook is already registered, `getUpdates` cannot operate alongside it. Use existing authorized event records or a new dedicated test bot. Do not remove another application's subscription. Telegram Bot API method URLs contain the bot token. Avoid browser history, shell history, request logs and screenshots.

### Register the callback

Use [telegram.env.example](examples/telegram.env.example) as a worksheet. Set the four values, keep AI disabled, turn on test messaging and restart. Create a case and approve exactly one Telegram thread with the peer ID. Then use the official `setWebhook` method through the authorized client.

|Request parameter|Value to provide|
|---|---|
|`url`|The registered HTTPS address ending in `/hooks/Telegram`|
|`secret_token`|Exactly the private `TELEGRAM_SECRET` value. AGAZHI requires at least 24 characters.|
|`allowed_updates`|Use the JSON array `["message"]` for this text exercise.|

Inspect `getWebhookInfo` for the intended URL, pending count and any last error. AGAZHI expects the `X-Telegram-Bot-Api-Secret-Token` header. A valid bot token alone cannot authenticate an incoming callback. Send a **fresh** private text after activation. Keep the first event synthetic and verify the evidence vault before enabling model processing.

**Frequent mistakes.** An old event may fall outside the five-minute freshness window. A bot-to-bot message or group post does not qualify. An update that contains an image without supported text cannot drive the conversation. A registration API success confirms configuration only. Check the actual thread and the tester's device.

## 4. Meta shared setup

Use [Meta for Developers](https://developers.facebook.com/apps/), [webhook setup](https://developers.facebook.com/docs/graph-api/webhooks/getting-started) and [Graph API Explorer](https://developers.facebook.com/tools/explorer/). Work under the business or testing organization that owns the sender.

1. Create or select an app with the required messaging product. Record the app name and App ID in a private configuration inventory so you can distinguish similarly named test apps.
2. Open **App settings → Basic** for the app signing the events. With appropriate administrator access reveal its **App secret**. Copy it to the channel's `*_SECRET` field. For Instagram confirm the signing app corresponds to the selected Instagram Login integration. Keep this secret separate from the Page or account access token.
3. Copy the supported Graph API version from that product's API setup or the app's selected version in Graph API Explorer. Use the complete version string, including the lowercase `v` and decimal point. The validator expects `v<major>.<minor>`. Do not paste the literal template or a full URL. All three connectors share one version variable. If the products cannot use a common authorized version, test one configuration at a time.
4. Generate a fresh verification token for each callback. Supply it as `*_VERIFY`. In the next sections obtain the product token, account and peer before attempting registration.
5. Set `ENABLE_TEST_MESSAGING=true` with only the intended channel populated, keep AI disabled and recreate the backend. In the product's **Webhooks** or **Configuration** screen enter the exact callback URL and verification token, then choose the dashboard's verification action.
6. For the GET request the application checks `hub.mode=subscribe` and the supplied `hub.verify_token`, then returns `hub.challenge`. This step does not prove the outgoing token works.
7. Subscribe to the intended messaging event field and associate the app with the relevant account or Page as required. POST authenticity depends on the sending app secret and `X-Hub-Signature-256` over the unchanged request body. If GET succeeds and POST fails, check signing app selection, raw-body preservation and the header.
8. Check test roles, recipient opt-in, access level, review requirements and the current permitted response window. AGAZHI does not query whether a platform currently permits the reply. Do not enable auto-replies until the account owner confirms permission.

## 5. WhatsApp Business Cloud API

**Official references** · [Cloud API](https://developers.facebook.com/docs/whatsapp/cloud-api/) · [Meta's official WhatsApp collection](https://www.postman.com/meta/whatsapp-business-platform/collection/wlk6lh4/whatsapp-cloud-api) · [WhatsApp example](examples/whatsapp.env.example).

1. In the selected Meta app add WhatsApp and open **API Setup** or its equivalent getting-started panel. Select the correct business portfolio and a dedicated test sender. A personal WhatsApp login cannot supply a Cloud API token.
2. Locate the temporary test access token in the setup panel. Copy it to `WHATSAPP_TOKEN`. Check its expiry before rehearsal. For a managed longer-running test, have the authorized business administrator issue a suitably scoped system-user token for the relevant asset. Do not put a business administrator's login password into the file.
3. Verify `whatsapp_business_messaging` for sending. Account, asset or subscription management may require `whatsapp_business_management` and additional business grants. Confirm actual permissions on the token and the associated asset.
4. The panel can display the sending phone number, **Phone Number ID** and **WhatsApp Business Account ID** (WABA ID). Copy only **Phone Number ID** to `WHATSAPP_ACCOUNT`. The WABA ID may identify the resource used for subscription management. It is not the sender resource in the message endpoint.
5. Add and verify the consenting test recipient using Meta's testing controls. Use the digits of the approved WhatsApp sender as represented in the inbound `messages[0].from` field for `WHATSAPP_PEER`. Confirm international country-code formatting against a real authorized test event. Do not include spaces, punctuation or a leading plus.
6. Set `WHATSAPP_SECRET` to the signing app secret and `WHATSAPP_VERIFY` to the independent local verification value. Complete the shared setup using `/hooks/WhatsApp`. Confirm the appropriate WhatsApp Business Account subscription and `messages` event field.
7. Approve the thread and ask the tester to send a private, plain-text catalogue question to the test number. Confirm the incoming `metadata.phone_number_id` equals `WHATSAPP_ACCOUNT`. The app uses the message's `id`, `timestamp`, `from` and `text.body`.
8. For the supervised reply trial, confirm an eligible user-initiated session and current platform rules. This adapter constructs text replies to the approved peer. It has no template workflow for starting a new window. Leave the conversation paused if a template or further approval is required.

A status-only webhook can arrive independently of an incoming message. Delivery callbacks are not reconciled into the timeline. Check the test device before claiming successful delivery.

## 6. Facebook Messenger

**Official references** · [Messenger Send API](https://developers.facebook.com/docs/messenger-platform/send-messages/) · [Meta's Messenger collection](https://www.postman.com/meta/messenger-platform-api/documentation/iyp204x/messenger-platform-api) · [Messenger example](examples/messenger.env.example).

1. Select an authorized test Facebook Page and an app with Messenger access. Confirm the person connecting the Page has the necessary Page tasks. Verify the app's `pages_messaging` authorization and any grant needed to manage the Page subscription.
2. In Messenger API settings connect the Page, select that Page and generate its **Page access token**. Enter it in `MESSENGER_TOKEN`. A short-lived user authorization used to connect the Page is a different credential.
3. Enter the Page's numeric ID in `MESSENGER_ACCOUNT`. Confirm it matches the inbound event's `entry.id` and `recipient.id`. Avoid copying the developer App ID.
4. Have an approved tester initiate a conversation with the Page. From an authorized test event copy `sender.id`, the Page-scoped ID (PSID), to `MESSENGER_PEER`. The same tester can have different IDs on different Pages. A public profile ID cannot substitute for the PSID.
5. Set `MESSENGER_SECRET` and `MESSENGER_VERIFY` as above. Register `/hooks/Messenger`, subscribe the Page to messages and ensure the sender has the appropriate role while the app is in development.
6. Approve one thread, then receive a new plain-text message. Echo events are ignored for replies. The outbound adapter uses the Page message endpoint and response messaging type. Reconfirm response eligibility before activating AI.

## 7. Instagram professional account

**Official references** · [Instagram API with Instagram Login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/messaging-api/) · [Meta's Instagram collection](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api) · [Instagram example](examples/instagram.env.example).

1. Use an authorized professional test account, such as a business or creator account. In the developer app select the Instagram API setup that uses **Instagram Login**. This implementation sends to `graph.instagram.com`. Different login products can issue different tokens and permissions.
2. Add the professional account to the permitted test setup and complete the account owner's authorization. Confirm messaging access including `instagram_business_manage_messages` and the account permissions required by the chosen flow. Verify account-level message access settings and test roles.
3. Copy the resulting professional-account access token into `INSTAGRAM_TOKEN`. Confirm its expiry and the authorized account. A Messenger Page token is unsuitable for this connector.
4. Set `INSTAGRAM_ACCOUNT` to the numeric professional account ID expected in `entry.id` and `recipient.id`. The Instagram username or Meta developer app identifier will not match.
5. Ask a consenting tester to initiate a private message. From the approved event copy the Instagram-scoped sender ID (IGSID) into `INSTAGRAM_PEER`. Use the ID scoped to this exact professional account.
6. Set `INSTAGRAM_SECRET` to the applicable signing secret and `INSTAGRAM_VERIFY` to your new callback verification value. Register `/hooks/Instagram` and subscribe the appropriate account to messaging events. Approve a thread and test a new text. Verify that the received payload matches the parser before trying any reply.

## 8. X transport limitations

Use [X's developer console](https://console.x.com/), [authentication overview](https://docs.x.com/fundamentals/authentication/overview) and [API documentation](https://docs.x.com/x-api/introduction) for current access requirements. The existing adapter targets the v2 direct-message conversation endpoints. Availability, current messaging product compatibility and subscription entitlement must be confirmed for the authorized project.

|Variable|Meaning for a future authorized transport evaluation|
|---|---|
|`X_TOKEN`|OAuth 2.0 access token obtained through a permitted user authorization flow. An app-only token, refresh token, client ID or client secret cannot substitute.|
|`X_ACCOUNT`|Numeric user ID of the account authorizing the integration.|
|`X_PEER`|Numeric user ID of the consenting test peer.|

Check the selected read and write endpoints for the exact grant set, including applicability of `dm.read`, `dm.write`, `users.read` and `tweet.read`. Do not request unrelated scopes. The application provides no OAuth redirect, token refresh, inbound polling job or dashboard thread for X. Its connector contains transport methods. Even populated credentials cannot complete an X demonstration. Leave these values blank during normal operation.

## 9. Run one supervised channel trial

1. Check consent, permitted time window, account ownership and HTTPS ingress. Use synthetic text only. Confirm AI is off. In **Integrations** look for the expected channel and review its status.
2. Create a case with a future expiry and a small reply limit. In **Conversations** select the channel, paste the exact `*_PEER` value into **Test account**, confirm authorization, submit and approve. Exactly one ACTIVE thread across all cases may use that platform and peer.
3. Ask the permitted tester to send one fresh private text. Open the conversation and evidence vault. Confirm the timestamp, account, original message identifier and text. A successful HTTP acknowledgement alone is insufficient.
4. Complete the [isolated AI trial](API_CONFIGURATION.md) if it has not already passed. With the owner's approval enable both switches and recreate the backend. A previous inbound event is not replayed automatically. Arrange a fresh product message.
5. Verify the incoming record, separate AI response, API acceptance record and actual text visible on the intended device. Check an unexpected but benign change in product availability. Record the observed context change without claiming an outcome you did not see.
6. Pause or take over the thread. Takeover suppresses automation. The current dashboard supports manual outgoing text only in Lab threads. Paused platform events are rejected and may be retried by the provider. Avoid repeated test traffic.
7. Complete the thread. Disable both switches, recreate the backend and remove the dedicated test callback or subscription through the authorized provider controls. Revoke temporary credentials. Keep only redacted, approved proof.

### Diagnostic map

|Observation|Likely cause and next check|
|---|---|
|RESTRICTED|Messaging disabled, incomplete fields, nonnumeric participant, short Telegram secret or malformed Graph version.|
|PENDING_APPROVAL|Local configuration shape passed. No API authentication or delivery is proven. The app keeps live verification false.|
|Callback 403|Check channel case, feature switch, signature header, exact secret, challenge value, timestamp and clock synchronization.|
|Callback 409|Check that exactly one matching route is active, the scope remains open, its owner is enabled and the reply cap has not been reached.|
|Callback 413|Request body reached the backend limit of 65,536 bytes. Use a small, single synthetic text.|
|Callback 422|Check for an unsupported payload, missing text, an unapproved sender, multiple matching text events or a status-only update. The app accepts exactly one eligible text per callback.|
|Duplicate acknowledged|A stored external key already exists. Confirm one original message and no second automatic reply.|
|Provider 401 or 403 on send|Review token expiry, account binding, app permissions and the messaging window. Do not retry with broader access without approval.|
|Provider 429|Stop and observe the provider's rate limit. The platform send adapter does not automatically retry.|
|Delivery unconfirmed or FAILED|Inspect the authorized account's delivery state before any new attempt. A timeout does not prove the remote side did not receive it.|

The parser admits events within five minutes of the server clock, including clock skew. A successful parse can preserve the **entire raw webhook body**, even if only one matching message was selected. Isolate the sender and app to prevent unrelated events or third-party data entering the exercise. There is no attachment archive, general history synchronization, automatic token refresh or final delivery reconciliation.

### Evidence record for each channel

Record the channel, test authorization reference, case reference, UTC time, model ID, redacted sending account, redacted participant, incoming and outgoing message references, recipient confirmation, pause result and any failure. Store the official evidence separately under access control. Never include keys, webhook secrets, verification values, personal phone numbers or unredacted payloads in a public submission.

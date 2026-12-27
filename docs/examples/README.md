# Configuration examples

Use the [complete template](../../.env.example) for the private root file. These worksheets show just the assignments for each task. They are tracked examples. Never save real values in this directory.

|Exercise|Worksheet|What to change in the private copy|
|---|---|---|
|Docker Compose|[compose.env.example](compose.env.example)|Generate three distinct values and leave DATABASE_URL empty.|
|Model in Lab A|[openai.env.example](openai.env.example)|Confirm the example ID is available, supply your project key, then enable AI after approval.|
|Telegram|[telegram.env.example](telegram.env.example)|Use a dedicated bot and one tester's private numeric ID.|
|WhatsApp|[whatsapp.env.example](whatsapp.env.example)|Use the sending Phone Number ID and the verified tester's inbound sender value.|
|Messenger|[messenger.env.example](messenger.env.example)|Use a Page token and that Page's scoped tester ID.|
|Instagram|[instagram.env.example](instagram.env.example)|Use Instagram Login credentials and the matching scoped tester ID.|

The X transport has no application route. Its fields are documented only in the main template to avoid implying that a runnable configuration exists.

### Combining settings

For a Compose deployment with OpenAI and Telegram, update the infrastructure lines first. Start once and confirm local login. Then update the AI lines, leaving messaging disabled. Run the [Lab acceptance procedure](../API_CONFIGURATION.md). Finally complete the Telegram lines and register the callback as described in [channel setup](../PLATFORM_INTEGRATIONS.md). Keep exactly one assignment for each global switch. Copying entire sections into an existing file can create duplicate switch definitions.

Each example starts with outbound features disabled. A previously running backend retains its existing settings until restarted or recreated.

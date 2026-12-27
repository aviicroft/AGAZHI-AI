# Six demonstration workflows

Run the local launcher and sign in. Create LAB-001, choose Product availability, set a future expiry, choose ten replies and confirm test consent. Use a new reference on repeat runs.

1. **Connectivity**. In Conversations add Shop A with account harbour. Submit and approve. Run enquiry and Try alternate layout. Repeat for Shop B with studio. Compare the catalogue chat with the seller enquiry. Inspect the vault for URL, product, seller and message. The separate live Telegram and WhatsApp demonstration remains blocked. Follow [live verification](PLATFORM_INTEGRATIONS.md).
2. **Autonomous conversation**. Blocked until an approved OpenAI model is configured. In a fresh Lab thread supply a synthetic colour change after the first response. Check whether the next question adapts. An escalation or static shop response is not proof of this requirement.
3. **Extraction**. Approve Lab A for atlas. Record `Product: lamp; lab@example.invalid; payment: demo@upi`. Compare Indicators with the original text and UUID.
4. **Correlation**. Repeat in Lab B for birch. Inspect the proposed exact match and both sources. Use the graph for orientation. The association concerns a shared value only.
5. **Intervention**. Pause Lab A. Confirm message entry disappears. Review the match with a note and accept or reject. Check Audit logs. For local manual control choose Takeover, then Manual, and record a benign catalogue response.
6. **Export**. Download PDF, CSV, XLSX and ZIP under Reports. Check the PDF timeline and source references. Verify the archive using [preservation instructions](EVIDENCE_PRESERVATION.md). Compare its digest with the export event.

For an automated run from the root use `.venv\Scripts\python e2e\demo.py` after building the frontend. Stop local services occupying the shop ports first. The run uses a temporary database and replaces the synthetic samples. It does not execute steps requiring real providers.

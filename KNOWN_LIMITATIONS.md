# Known limitations and acceptance gates

### External tests

Telegram, WhatsApp and OpenAI are BLOCKED_BY_CREDENTIALS. Provider permission and approved HTTPS ingress are also outstanding. No live messages, delivery proof or successful model responses are claimed. Messenger and Instagram have partial text adapters with unverified grants. X has direct transport methods only. Its event routing and dashboard controls are NOT_IMPLEMENTED. Integration status reflects configuration only. It cannot certify provider availability, token expiry or final delivery. Follow [platform verification](docs/PLATFORM_INTEGRATIONS.md).

### Functional scope

- One external peer per platform. Only single recent inbound text events on a unique active route are supported. Batched events, callbacks for delivery status, attachments, remote history synchronization and failure recovery need implementation and provider tests. Paused or exhausted threads reject incoming events. There is no durable reply queue.
- Manual takeover suppresses automation. Manual composition is available only in Lab threads. Permissions derive from the channel and state. Custom escalation text is recorded for human use. External availability, message-window permission and participant consent must be confirmed by the operator.
- Three analysis functions use deterministic rules. Only the conversation function has an external model adapter. The restricted vocabulary may cause an escalation. Semantic extraction, autonomous profiling, provider validation and comprehensive behaviour classification remain unverified or absent. Labelled fields and regular expressions can miss or misclassify values. Unknown is an explicit result.
- Cross-case matches compare directly observed normalized identifiers and require access to both records. Reviews are separate from single-case exports. Same-case similarity uses designated labelled descriptions. Contradictions cover changed names or locations within one thread. The graph shows the first eight intra-case suggestions. No automatic identity conclusions are supported.
- Storefront interaction is limited to the supplied local origins and semantic interfaces. The enquiry is fixed. Arbitrary websites are unsupported. Local boundary tests cover challenge text, password forms and a cross-origin product link. Unrecognized interface variants may still fail.
- Profiles are computed views. Scope, annotations and approvals share JSON or event storage. The complete requested normalized entity set is not implemented. Reports use built-in Latin fonts. Use original JSON for Unicode fidelity. Files reside on the downloading client. No central signed evidence archive or storage encryption is included.
- The UI has a polling fallback. Graph interactions, all role-specific views, visual accessibility, large datasets, multiple concurrent operators and every negative scenario have not been exhaustively tested. The API returns full case snapshots. SQLite is intended for small local demonstrations. See [test results](docs/TEST_RESULTS.md).

### Remaining review

Validate every unresolved row in the [matrix](docs/REQUIREMENTS_TRACEABILITY.md) and record evidence before changing its state. This build does not establish legal admissibility, production readiness or full hackathon compliance.


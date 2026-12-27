# Consolidated outputs

|ID|Output|Storage or derivation|Source and constraint|Interpretation|
|---|---|---|---|---|
|C1|Case reference|cases.reference|Unique investigator input of 2 to 60 word characters or hyphens|Reference to a test file|
|C2|Platform|threads.platform|Enumerated channel, lab or shop|Does not prove external connectivity|
|C3|Account identifier|threads.account|Consented participant identifier with approved syntax|External peer must match configured ID|
|C4|Integration status|Connector.status|Environment checks at request time|Restricted or pending, no verified flag promotion|
|C5|Conversation status|threads.state|Server transition table and scope reset|State alone cannot override expiry|
|C6|History|messages.body|Original incoming or outgoing text and direction|External payload stored separately when available|
|C7|AI actions|events.action and messages.direction|Controller actions and guarded AI replies|Mock response tests only|
|C8|Extracted identifiers|findings.value and normalized|Literal matches with original message FK|Presence is not ownership|
|C9|Associated accounts|findings.related and /matches|Paired message IDs or computed authorized pairs|Requires human review|
|C10|Fraud classification|findings.kind=Behaviour|Keyword categories or Unknown|Tentative only|
|C11|Behavioural findings|findings.reason|Rule explanation supported by message ID|Review required|
|C12|Identity information|findings.classification|Observed values and labelled claims|No real identity resolution|
|C13|Evidence reference|messages.id|UUID with case and thread foreign keys|Reference retained in package|
|C14|AI assessment|No model assessment stored|Controller decisions only|Model assessment unavailable|
|C15|Human verification|findings.status and events.details|Pending, accepted or rejected by authorized user|Applies to a finding only|
|C16|Remarks|events.details.remark|Nonempty note attached to a review event|Original content unchanged|
|C17|Report export|events.details.sha256|Hash recorded at download generation|Integrity check only|

Times are stored as UTC ISO strings. The dashboard converts them to browser-local time. Empty optional fields mean no input was supplied. IDs link records within the original database. JSON exports preserve those identifiers. Cross-case review events require access to both cases and are excluded from single-case downloads.

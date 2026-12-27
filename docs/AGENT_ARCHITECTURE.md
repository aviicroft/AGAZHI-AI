# Conversation and analysis functions

The conversation controller gates each turn by approval, expiry, enabled owner and reply count. Incoming messages synchronously enter rule-based extraction and comparison. Profiles derive from stored findings at read time. Only the optional OpenAI adapter calls a model. It receives the objective and up to twelve filtered message bodies. Its structured action can pause or propose one product question. The output must match a limited vocabulary. Failures pause the thread. Model configuration does not establish successful model access.

```mermaid
flowchart LR
 Controller --> Extraction --> Correlation --> Profile
 Profile --> Reports
 Controller -->|opt in| Model --> Validation --> RevisionCheck
 RevisionCheck --> Reply
 RevisionCheck --> Pause
```

```mermaid
stateDiagram-v2
 DRAFT --> PENDING_APPROVAL
 PENDING_APPROVAL --> ACTIVE
 ACTIVE --> PAUSED
 PAUSED --> ACTIVE
 ACTIVE --> FAILED
 ACTIVE --> COMPLETED
 FAILED --> COMPLETED
 PAUSED --> COMPLETED
```

Takeover sets the manual flag on an active thread. Pause and resume clear it. Scope edits reset noncompleted threads to draft. Completion is also available before activation. A changed revision invalidates pending work. Browser enquiries use fixed questions independently of the model.

# System architecture

A single FastAPI service owns authorization, analysis, exports and integration dispatch. The local launcher cohosts the compiled client and runs two independent HTTP servers. Compose separates those processes.

```mermaid
flowchart LR
 Browser --> React
 React -->|Bearer HTTP and WS invalidation| FastAPI
 FastAPI --> SQLAlchemy --> Database
 FastAPI --> Rules
 FastAPI --> ReportLab
 FastAPI --> Playwright --> Shops
 FastAPI -. opt in .-> OpenAI
 Hooks --> FastAPI
 FastAPI -. restricted replies .-> Channels
```

The dashboard refetches scoped snapshots. WebSocket messages carry an event count, with periodic HTTP refresh as a fallback. No persistent job queue exists. A process failure can interrupt a background reply.

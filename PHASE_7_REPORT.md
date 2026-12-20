# Phase 7 report

Phase 7 adds a separately executable localhost resource service for synthetic documents. The gateway communicates using a temporary per-demo service bearer credential and sends an Ed25519 capability. The child owns the synthetic workspace path and independently verifies capability claims before read-only access.

```mermaid
flowchart LR
 C[Requesting client] --> G[Gateway process]
 G -->|temporary service credential + signed capability| R[Resource-service child process]
 R -->|owns path| W[Synthetic workspace]
 G --> A[(Gateway audit)]
```

Verified: process startup/readiness, localhost authenticated communication, permitted synthetic read, denied traversal with no read, controlled service shutdown, and fail-closed service unavailability. The test proves separate process lifecycle, not separate Windows OS identity. Gateway and service still run under the same account in this demonstration. Docker configuration remains unverified at runtime.

Approval lifecycle records are stored in the versioned approvals SQLite database. They are not yet mirrored into the gateway’s hash chain, so this remains a Phase 8 consistency task.

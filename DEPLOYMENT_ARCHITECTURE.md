# Deployment architecture

```mermaid
flowchart LR
  Agent[Agent host] -->|MCP or local API| G[Gateway]
  G --> P[Deterministic policy]
  G --> AP[Approval store + outbox]
  AP --> AU[Hash-chain audit projector]
  G -->|signed capability| R[Protected resource service]
  R --> W[Synthetic workspace]
  UI[Future local dashboard] -->|127.0.0.1 API| G
```

The tested local process demo keeps the resource workspace in the child service.
The proposed Compose demo gives only that resource service the read-only mount.
Neither design is a verified Windows service identity/ACL deployment in this
environment. See `WINDOWS_DEPLOYMENT.md` and `DOCKER_DEMO.md`.

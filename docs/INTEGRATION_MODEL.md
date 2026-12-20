# Cross-agent integration model

Your Warden treats integrations as evidence claims, not marketing labels.

| Provider type | Phase 5 support | What is actually done |
|---|---|---|
| Your Warden native | Implemented | Synthetic runtime verification of its own components |
| Synthetic MCP | Implemented | Local stdio MCP flow already tested in Phase 4 |
| Generic YAML/JSON config | Implemented | Explicit-file parsing, redacted summary, fingerprint |
| Claude Code/Codex | Partial | Registry entry and future read-only adapter design only |
| Gemini CLI/Cursor | Planned | No compatibility claim |
| Docker environment | Partial | Compose configuration validation recorded; runtime isolation unverified |

Future providers should implement a read-only `assessment` method and an optional controlled `verification` method, each declaring source schemas, supported versions, evidence fields, and limitations. Providers must not auto-discover or change client configuration.

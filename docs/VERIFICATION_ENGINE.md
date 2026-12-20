# Verification engine

Every profile requirement maps to a registered deterministic check. The runner creates a new temporary directory, runs the check, sanitizes evidence, then deletes the fixture. This gives repeatability without inspecting the host or retaining test documents.

| Category | Implemented examples |
|---|---|
| Identity/permissions | valid, missing, expired, revoked credentials; reviewer separation; default deny; explicit allow |
| Workspace | allowed read; restricted read pending approval; traversal; unsupported file; extension; size; unsupported write-like tool |
| Approval | requirement, single-use consumption, request digest binding |
| Audit/evidence | event creation, chain consistency, document-content minimisation |
| Capability | subject, resource, operation, expiration, revocation, policy-version mismatch at independent service |
| Reliability | invalid/missing policy, unavailable capability database, controlled protected-service failure |

`graceful_shutdown` is a deliberately unsupported OS/process check and returns `UNVERIFIED`. Requirements with no registered check also return `UNVERIFIED`, never `PASS`.

```mermaid
sequenceDiagram
  participant CLI as warden verify
  participant Profile as YAML profile
  participant Engine as Verification engine
  participant GW as Existing gateway
  participant RS as Resource service
  participant Report as Local report
  CLI->>Profile: load and validate
  CLI->>Engine: run profile
  Engine->>GW: synthetic trusted request
  GW->>RS: capability-mediated read where applicable
  RS-->>Engine: observed result/count
  Engine->>Report: sanitized check result
  Report-->>CLI: terminal, JSON, Markdown, or HTML
```

Adding a check means adding a deterministic function in `warden_v2/verification.py`, registering it in `_CHECKS`, adding a documented YAML requirement, and adding a regression test. Do not add a check that reads user files or merely recognizes a configuration label as a passed guarantee.

# Architecture

## Components and separation of duties

```mermaid
flowchart TB
  Client[REST client or MCP host] --> Auth[IdentityRegistry]
  Auth --> Gateway[EnforcementGateway]
  Gateway --> Validator[Request validator]
  Validator --> Engine[PolicyEngine]
  Engine --> Approval[ApprovalStore]
  Gateway --> Audit[AuditStore]
  Gateway --> Adapters[Mock or read-only real adapter]
  Approval --> DB[(SQLite)]
  Audit --> DB
  Adapters --> FS[Synthetic workspace file]
  Adapters --> HTTP[In-memory HTTP receipt]
  Adapters --> Git[In-memory Git receipt]
```

`EnforcementGateway.handle()` is the only implementation path that invokes adapters. Validation turns user arguments into canonical arguments and a SHA-256 request digest. The policy engine receives the trusted identity plus canonical request and returns a decision; it has no adapter reference. Adapters have no policy reference.

## Policy precedence

Policies contain an ordered list of rules. The first matching rule wins. If no rule matches, `default-deny` is returned. Invalid policy shape, unknown rule effect, unknown match field, duplicate rule ID, missing tool match, or unparseable YAML is an error; callers must not replace a running policy with that policy.

Valid matching fields are `tool`, `roles`, `workspaces`, and `destination_hosts`. Roles are from the local trusted identity registry, not caller body fields. Workspace names map to local configured roots; the caller supplies only a relative path.

## Approval flow

```mermaid
sequenceDiagram
  participant A as Agent
  participant G as Gateway
  participant S as SQLite approval store
  participant R as Reviewer
  participant T as Protected adapter
  A->>G: git.commit canonical request
  G->>S: create request-bound PENDING approval
  G-->>A: REQUIRE_APPROVAL + approval ID
  R->>S: approve as separate reviewer
  A->>G: same request + approval ID
  G->>S: atomic consume: digest, tool, requester, expiry, policy version
  S-->>G: consumed once
  G->>T: authorized execution
```

An approval cannot be used by another identity, another tool, a changed request, an expired request, a second execution, or a changed policy version.

## Interface boundaries

`app.py` binds no public transport itself; run Uvicorn with `--host 127.0.0.1`. Its agent endpoint accepts a local client key and its administration endpoints require a separate approval-authority key. `mcp_server.py` offers three wrapper tools but calls the same gateway. It is a transport adapter, not another policy engine.

Phase 3 adds `mcp_real_server.py`, an official Python MCP SDK stdio server that advertises only a real synthetic-filesystem read tool. `mcp_client_demo.py` is a distinct process client and verifies discovery and structured invocation over the actual protocol.

## Phase 7.5 local dashboard boundary

```mermaid
flowchart LR
  UI[Future local React UI] -->|localhost, session or dev key| API[/api/v1 FastAPI/]
  API --> Core[Existing gateway, approvals and audit core]
  API --> Evidence[Bounded local verification/report evidence]
  Core --> Policy[Deterministic policy engine]
  Core --> Adapter[Registered protected adapter]
  Policy -->|DENY| Stop[No adapter execution]
  Adapter --> Audit[SQLite audit chain]
```

The API is a presentation and evidence boundary, not a replacement enforcement
path. It does not expose an arbitrary file-read or generic tool-execution
endpoint. It uses the existing policy, approval, audit, and adapter components;
the future dashboard must not reimplement authorization logic in JavaScript.
`docs/dashboard/openapi.json` is generated from the live application factory.

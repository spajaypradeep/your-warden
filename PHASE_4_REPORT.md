# Your Warden — Phase 4 report

Phase 4 introduces signed, short-lived capability-based authorization and an independently validating protected filesystem service. The requesting client uses only a workspace label and relative path; it does not receive the protected root path.

```mermaid
flowchart LR
  C[Requesting MCP client] --> G[Your Warden gateway]
  G --> P[Policy and approval]
  P -->|allow| I[Ed25519 JWT capability issuer]
  I --> A[Resource-service adapter]
  A --> S[Protected filesystem service]
  S --> V[JWT verify, revoke, single-use consume]
  V --> F[Only service owns synthetic workspace]
  G --> L[(Gateway audit)]
```

## Implemented

- Ed25519 JWT capabilities issued with subject, resource, operation, expiration, `jti`, policy version, intended audience, and `single_use` claim.
- Resource service independently verifies signature, issuer, audience, expiration, policy version, allowed subject, resource, operation, revocation, and single-use state before filesystem access.
- Gateway mints a capability only after deterministic policy authorization and any requested human approval.
- Resource service owns the workspace root in the Phase 4 runtime; agent identity stores only `resource-service-owned` as a label.
- Phase 4 MCP server exposes exactly one Warden-mediated protected-resource read tool.

## Actual evidence

- Final automated suite: **42 passed, 1 skipped in 15.45 seconds**. The skip is the existing environment-dependent symbolic-link creation test.
- `demo_phase4.py` showed two successful resource reads only: one permitted and one independently approved. Rejected, expired, revoked, and missing/forged authorizations did not add successful reads.
- Phase 4 MCP discovery returned exactly `read_protected_document` and invocation returned `ALLOW` / `EXECUTED`.

## Boundary honesty

The Phase 4 local demonstration separates code ownership, capability verification, and resource configuration; it is not OS process isolation because the local runtime constructs objects in one Python process. Docker Compose syntax and security configuration were validated, but containers were not started, so runtime mount/process isolation remains untested.

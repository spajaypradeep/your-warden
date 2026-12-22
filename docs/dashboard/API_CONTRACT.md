# Dashboard API contract

The future dashboard consumes the local versioned FastAPI surface at `/api/v1/`.
It is a loopback-development API, not a public multi-tenant service. The
generated source of truth is [openapi.json](openapi.json).

```mermaid
sequenceDiagram
  participant UI as Local dashboard
  participant API as Your Warden API
  participant Core as Existing domain core
  participant DB as Local SQLite evidence
  UI->>API: HttpOnly-session request
  API->>Core: use policy/approval/audit services
  Core->>DB: bounded records only
  API-->>UI: sanitized JSON + X-Request-ID
```

Public health/version/auth-status routes are unauthenticated. Viewer routes need a
requester session; policy, approval, audit and verification mutations need a
reviewer session. A page response uses `items`, `limit`, `offset`, and `total`.
`limit` is capped at 100 by the API even if a caller supplies more.

| Group | Endpoints | Data source |
|---|---|---|
| System | `health`, `version`, `system/status`, `system/diagnostics` | local runtime diagnostics |
| Authentication | `auth/status`, `local-session`, `local-session/logout` | CLI-provisioned digest-only credentials + in-memory cookie |
| Overview | `overview`, `overview/verification`, `overview/activity` | persisted evidence summaries |
| Verification | `POST/GET verifications`, result/evidence routes | synthetic `VerificationRun` JSON |
| Profiles/policies | `profiles`, `policies` | bundled profile and active policy objects |
| Approvals/audit | approval action routes, `audit`, summary/integrity | versioned SQLite stores |
| Integrations/assessments | integrations and assessment routes | registry + explicit supplied config inventory |
| Isolation/reports/history | isolation status/evidence, reports, history | actual local state; empty/unsupported when absent |

The API never accepts an arbitrary filesystem path for a read/execution action.
The assessment endpoint accepts bounded configuration content, stages it only
for parsing, then removes it. It stores only the sanitized inventory.

`demo-session` exists only in the separately launched `start-warden.ps1 -Demo`
environment; it is absent from normal operation and grants a viewer-only session.

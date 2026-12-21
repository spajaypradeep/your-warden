# Frontend API mapping

The generated source of truth is `docs/dashboard/openapi.json`.

| Dashboard route | Real API dependency | Action / permission |
|---|---|---|
| Overview | overview, activity, verification, integrations, isolation | viewer |
| Verification Centre | profiles, verifications | reviewer creates; viewer reads |
| Integrations | integrations, assessments | reviewer assesses explicit content |
| Profiles | profiles, profile detail | viewer; reviewer can run |
| Policies | policies, policy, versions | reviewer |
| Approvals | approvals and action endpoints | reviewer |
| Audit | audit, summary, integrity | reviewer |
| Drift | history, comparisons | viewer |
| Isolation | isolation status/evidence | viewer |
| Reports | reports and download | viewer |
| Diagnostics | health, version, diagnostics, status | viewer |
| Settings | local session, version | viewer |

The dashboard additionally calls `GET /api/v1/local-session`, added in Phase 8,
to render the role of an existing HttpOnly cookie after reload. It cannot create,
extend, or elevate a session.

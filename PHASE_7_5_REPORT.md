# Phase 7.5 report

Phase 7.5 completes the feasible local backend foundation for a future dashboard.
It adds approval/audit consistency, a versioned API, CLI/service lifecycle work,
package-data repair, a synthetic Compose design, reporting, benchmarks, and
dashboard/learning handover. It is not a production-readiness claim.

## Baseline versus final

| Item | Baseline | Final |
|---|---|---|
| Branch base | `1ca8c1b` | `codex/phase7-5-backend-completion` |
| Full tests | 55 passed, 1 skipped, 37.11s | 63 passed, 1 skipped, 1 warning, 86.52s |
| Approval audit | separate lifecycle SQLite events | durable outbox projected idempotently into hash chain |
| Dashboard backend | legacy local routes | `/api/v1`, auth, pagination, OpenAPI |
| Docker | Phase 4 scaffold | gateway/resource/client Compose and static validation |

## Verified implementation evidence

- Approval requested, granted, rejected, expired, revoked and consumed events
  commit with state. Projection is idempotent by audit `source_event_id`.
- A projection outage after approval consumption fails closed before adapter use.
- API tests cover authentication, reviewer routes, validation, pagination,
  persisted verification/report retrieval and stable verification IDs.
- Compose static validation passed; only the resource service has the synthetic
  protected read-only mount and no privileged/host-network/Docker-socket setting.
- The 0.7.0 wheel includes profiles, policies and provider fixtures. An installed
  console/module ran outside the source checkout with existing dependencies.
- The rebuilt exact-source wheel completed `warden demo full`; it produced the
  Northstar isolation evidence and offline HTML report. Its exit status 1 is
  expected because the synthetic agency scenario intentionally includes FAIL.
- The reproducible benchmark values are in `PERFORMANCE_REPORT.md`.
- `warden demo full` generated agency/provider/isolation/HTML evidence. Its
  status 1 is intentional because the agency demo includes a labelled synthetic FAIL.

## Blockers and unverified claims

- Docker Desktop named-pipe access was denied, so container runtime evidence is unverified.
- PyPI DNS failed, so clean dependency installation is unverified.
- Windows service identity, ACLs and protected credential storage were not authorised.
- Provider inventories do not certify third-party provider runtime behavior.

See `PHASE_7_5_MASTER_CHECKLIST.md` and `DASHBOARD_READINESS_REPORT.md`.

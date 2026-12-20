# Phase 7.5 master checklist

This is a living implementation record, not a roadmap disguised as evidence.
Statuses are based on source inspection and commands run in this workspace.

| Priority | Original phase | Requirement | Current implementation / source | Missing work | Verification method | Current result |
|---|---|---|---|---|---|---|
| P0 | 7.5 | Preserve Phase 7 baseline | Branch created from `1ca8c1b`; V1 untouched | Final regression still required | `pytest -q` before edits | IMPLEMENTED_AND_VERIFIED — 55 passed, 1 skipped, 37.11s |
| P0 | 7 | Approval lifecycle in audit chain | Transactional approval outbox and idempotent `ApprovalAuditProjector`: `approvals.py`, `approval_audit.py`, `audit.py`, `gateway.py` | Final documentation and report evidence | `tests/test_phase75.py` lifecycle/retry/outage cases | IMPLEMENTED_AND_VERIFIED — focused suite passed |
| P0 | 6/7.5 | Atomic approval transitions | SQLite `BEGIN IMMEDIATE`, ordered lifecycle rows, expiry transitions, single-use consumption | Multi-process load test beyond unit concurrency | Existing and new concurrency tests | IMPLEMENTED_AND_VERIFIED for synthetic SQLite scope |
| P0 | 7.5 | Explicit audit-outage handling | Pre-execution audit intent; approval consumption blocks adapter use if lifecycle projection fails | External-adapter final-record atomicity is impossible and documented | `test_audit_projection_failure...` | IMPLEMENTED_AND_VERIFIED; limitation remains |
| P0 | 7.5 | SQLite migration/versioning/indexes | Approval schema v3; audit schema v2; migration tests, WAL, FULL sync, busy timeout, indexes | Backup/recovery guide and final storage report | Legacy database migration test | IMPLEMENTED_AND_VERIFIED for tested migrations |
| P0 | 7.5 | Versioned dashboard API | `/api/v1/` FastAPI factory, local auth, pagination, bounded inputs: `warden_v2/api.py` | API contract/docs/OpenAPI export and broader endpoint testing | API test + generated schema | PARTIALLY_IMPLEMENTED |
| P0 | 7.5 | Dashboard API authentication | Requester/reviewer keys or short-lived in-memory HttpOnly localhost session; no CORS configured | CLI/dashboard bootstrap and production identity provider are out of scope | API authentication tests | IMPLEMENTED_AND_VERIFIED for local development API only |
| P1 | 4/7.5 | Runnable Docker Compose demo | Old Phase 4 scaffold only | Compose roles, health checks, generated synthetic-only choreography, static/runtime validation | `docker compose config`, then build/up if daemon reachable | PENDING |
| P1 | 7.5 | Docker runtime isolation | Docker CLI installed; daemon returned access denied | Daemon access/build/run/mount evidence | Docker runtime commands | ENVIRONMENT_BLOCKED |
| P1 | 7.5 | Windows deployment support | Phase 7 same-user process service; no privileged changes | Status/diagnostics and opt-in administrator guide | Local CLI and document review | PARTIALLY_IMPLEMENTED |
| P1 | 7.5 | Clean package installation | Phase 6 tested `pip install . --no-deps` in existing venv | Fresh venv/wheel/out-of-source validation | Disposable venv and wheel commands | PENDING |
| P1 | 7.5 | Guided `warden init` | Interactive/non-interactive init, profile/mode/provider/report selection, repeat protection: `cli.py` | Documentation and final smoke tests | `test_cli_init...` | IMPLEMENTED_AND_VERIFIED for local synthetic setup |
| P1 | 7.5 | CLI command inventory | Profiles, verification, integrations, reports/history/compare, service/isolation, audit, approvals now have real commands | Full smoke matrix and CLI reference update | CLI smoke tests | PARTIALLY_IMPLEMENTED |
| P1 | 7.5 | Offline HTML evidence | Existing self-contained report has cards/search/print/escaping | Add explicit provider/isolation/approval/audit sections from actual data | HTML tests and generated report | PARTIALLY_IMPLEMENTED |
| P1 | 7.5 | Customer demonstration | Agency and new isolation/full commands use fictional fixtures | Full evidence bundle and presentation docs | Demo execution test | PARTIALLY_IMPLEMENTED |
| P1 | 7.5 | Dashboard handover contract | None yet | `docs/dashboard/*`, OpenAPI export, page mapping | Schema export and docs review | PENDING |
| P2 | 7.5 | Benchmarks | Earlier Phase 4 benchmark exists | Reproducible Phase 7.5 measures/API timings/report | Benchmark command and report | PENDING |
| P2 | 7.5 | Learning material | Earlier phase teaching documents exist | Complete `docs/learning/` and founder catch-up/viva | Document review | PENDING |
| P2 | 7.5 | Final reports/handover | Earlier documents are stale for this sprint | Update all named final documents accurately | Final validation report | PENDING |
| Scope limit | 7.5 | Windows OS identity / ACL / service install | No administrator action taken | Administrator must perform and independently test it | Manual opt-in guide | ENVIRONMENT_BLOCKED / FUTURE_PRODUCT_FEATURE |
| Scope limit | 5/6 | Third-party coding-agent runtime certification | Parsers only inspect explicitly supplied configuration | Separate opt-in compatibility tests | Provider documentation + parser tests | OUT_OF_SCOPE for Phase 7.5 local prototype |
| Scope limit | 8 | React dashboard | No frontend is being built | Phase 8 implementation | N/A | FUTURE_PRODUCT_FEATURE |

## Consistency boundary

Approval state and audit may be separate SQLite files. Their shared transaction
boundary is the approval database: a state transition and its outbox event
commit together. Projection to the audit database is retry-safe and idempotent
by `source_event_id`, but it is eventually consistent if audit storage is down.
For an approval consumption, the gateway fails closed before adapter execution
when projection cannot complete. It does not make a local hash chain
tamper-proof or turn an arbitrary external adapter into a distributed
transaction.

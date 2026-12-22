# Phase 8 completion report

## Outcome

Phase 8 delivers a local React dashboard for Your Warden's existing FastAPI
contract. It is a connected evidence viewer and reviewer console, not a new
policy engine. The implementation remains a local prototype and does not claim
production readiness.

## Delivered

- Strict TypeScript React/Vite UI with a monochrome token system, original SVG
  mark, dark/light preference, desktop side navigation, mobile drawer, keyboard
  command palette, semantic status treatment, empty/error/loading states, and
  reduced-motion-aware CSS.
- Real typed `/api/v1` connectivity for Overview, Verification Centre and
  evidence detail, integrations/explicit assessment, profiles, policies,
  approvals, audit, drift, reports, isolation, diagnostics, and settings.
- Cookie-backed viewer/reviewer session discovery and one-time local bootstrap.
  The UI does not persist the bootstrap credential or decide authorization.
- Review actions use the API; policy enforcement and protected execution stay in
  the backend. Evidence charts use actual latest verification result counts and
  are code-split from the initial bundle.
- Unit/component/API contract coverage, OpenAPI export, a process-safe Windows
  launcher, onboarding and operational documentation.

## Evidence

| Check | Actual result |
| --- | --- |
| `npm test -- --run` | 3 files, 7 passed |
| `npm run typecheck` | passed with strict TypeScript |
| `npm run build` | passed; 2,060 modules; initial JS 370.63 kB / 111.21 kB gzip; chart chunk 396.45 kB / 109.18 kB gzip |
| `pytest -q tests/test_phase75.py` | 8 passed, 1 existing Starlette/httpx deprecation warning in 20.77s |
| `pytest -q` | 63 passed, 1 preserved Windows symlink skip, 1 existing warning in 161.94s |
| OpenAPI export | regenerated at `docs/dashboard/openapi.json` |
| dependency assessment | `npm audit` after Vitest/Zod update: 0 vulnerabilities across 225 packages |

The focused API test performs a real local session bootstrap, verifies role
gating, reads persisted verification evidence and report download metadata,
performs an explicit synthetic assessment, validates pagination, and checks the
exported contract. The enforcement suite remains the proof that a denied
adapter does not execute; the dashboard does not weaken that boundary.

## Unverified or blocked

The available browser execution surface could not reach loopback Vite despite
normal server startup output; it returned `ERR_CONNECTION_TIMED_OUT`. No
screenshots or browser end-to-end claim is made. Docker Desktop pipe access and
clean PyPI dependency installation remain previously recorded environment
blockers and were not retried without an environment change.

## Dashboard readiness verdict

**Ready for local engineering review, not ready for production deployment.**
The API contract, permission model, session shape, pages, build, and focused
regression checks are complete enough to begin a controlled browser visual QA
on a normal Windows machine. Production would still require a real identity
provider, TLS, CSRF strategy, durable sessions, rate limits, key rotation,
independent deployment hardening, browser E2E evidence, and validated Windows
or container isolation.

## Phase 8.1 update

Authentication onboarding now uses `warden auth` CLI commands and the API's
shared digest-only credential store. Phase 8.1 focused workflow tests plus the
existing suite total **66 passed, 1 skipped, 1 warning in 64.75s**; the frontend
suite totals **8 passed**. A live browser rendered the new login interface, but
the pre-change backend process must be restarted to expose the new auth routes.
See `PHASE_8_1_AUTH_ONBOARDING.md`.

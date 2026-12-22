# Handover

## Current Phase 7.5 state

Branch: `codex/phase7-5-backend-completion`. The V1 repository was not changed.
The foundation checkpoint is `a6cbf8b`; the completed Phase 7.5 checkpoint is
`1fd12a2`. Preserve both checkpoints. The expected working tree after this
handover-record commit is clean; runtime evidence remains ignored under `work/`.

The enforcement core now has deterministic policy, trusted local identity,
request-bound approvals, a durable lifecycle outbox, idempotent hash-chain audit
projection, capability-checked synthetic resource service, local API, and tests.
The strongest verified statement remains: a denied request does not invoke a
registered protected adapter; tests use execution counters to demonstrate this.

## Latest results

- Full test suite: **63 passed, 1 skipped, 1 warning in 86.52s**.
- Phase 7.5 focused tests: 8 passed.
- Docker Compose static config: passed. Docker runtime: blocked by Desktop pipe permission.
- Exact 0.7.0 wheel: rebuilt, installed with `--no-deps`, and validated outside source using existing dependencies.
- Clean dependency installation: blocked by PyPI DNS.
- Full synthetic demo: rebuilt package generated all evidence including
  isolation JSON and offline HTML; exit 1 expected due intentional synthetic FAIL.

## Resume commands

```powershell
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe export_openapi.py
.\venv\Scripts\warden.exe demo full --output-dir .\work\northstar-phase75
.\venv\Scripts\python.exe benchmark_phase75.py --samples 10 --output .\work\performance.json
docker compose -f compose.yaml --profile demo config
```

## Explicit limits

Do not claim Docker runtime isolation, Windows OS identity/ACL isolation, clean
dependency install, provider runtime enforcement, or production readiness. Read
`PHASE_7_5_MASTER_CHECKLIST.md`, `LIMITATIONS.md`, and
`DASHBOARD_READINESS_REPORT.md` before widening any claim.

## Phase 8 dashboard continuation state

Branch: `codex/phase8-dashboard`. Phase 8 checkpoints are `360b748` (foundation),
`f24d958` (strict TypeScript), `d2e2a60` (dependency baseline), and `98d248e`
(connected dashboard core). Preserve all of them.

The dashboard reads the local API through a typed client and an HttpOnly local
session; it contains no browser-side policy engine or tool adapter. Its latest
focused evidence is 7 frontend tests passed, strict TypeScript passed, production
build passed, and 8 focused backend API tests passed with one existing dependency
deprecation warning. Final full regression is 63 passed, 1 skipped, 1 warning in
161.94s. The `npm audit` following Vitest/Zod updates reported zero vulnerabilities
across 225 packages.

Browser screenshot and E2E proof are blocked here because the browser execution
surface cannot reach the loopback Vite service (`ERR_CONNECTION_TIMED_OUT`). Do
not claim visual validation. Run `./start-warden.ps1` on a normal Windows
workstation, capture the required routes under `docs/dashboard/screenshots/`,
then update `VISUAL_QA_REPORT.md`.

## Phase 8.1 authentication onboarding

Checkpoint follows Phase 8. The dashboard now uses CLI-provisioned
digest-only credentials instead of Phase 2 static demo keys. First use is
`warden auth setup`; issuance, list, revoke, and security logout require an
existing reviewer credential through a hidden prompt. The API checks the same
store for session creation and on subsequent cookie requests, so revoked or
expired credentials fail closed. Normal and `-Demo` launcher state are separate.

Validation: 66 passed, 1 skipped, 1 existing TestClient deprecation warning in
64.75s; frontend 3 files, 8 passed; strict TypeScript and production build
passed. Browser validation reached the new login UI, but the previously running
backend lacked the newly added `/auth/status` route, proving the user must stop
and restart the launcher before use. No credentials were entered in browser QA.

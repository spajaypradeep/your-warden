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

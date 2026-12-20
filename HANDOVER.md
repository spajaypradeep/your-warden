# Handover

## Current state

Your Warden is at Phase 6. The original V1 code is untouched. Phase 2–5 work remains, with packaging, approval revocation, diagnostics, and explicit-file provider assessment added.

## Verified commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe demo_phase4.py
.\.venv\Scripts\python.exe mcp_phase4_client.py
.\.venv\Scripts\python.exe benchmark_phase4.py
.\.venv\Scripts\python.exe warden.py verify --profile software-agency
.\.venv\Scripts\python.exe warden.py demo --output-dir .\examples\northstar
```

Latest full verification: 54 passed, 1 skipped in 64.63 seconds. The skip is symbolic-link creation denied by the current Windows environment.

## Key files

- `warden_v2/gateway.py`: central decision/action path and capability issue hook.
- `warden_v2/capabilities.py`: standard Ed25519 JWT issue/verify/revocation/consumption.
- `warden_v2/resource_service.py`: independent capability check before protected filesystem read.
- `warden_v2/phase4_runtime.py`: synthetic setup; gateway identity has no root path.
- `tests/test_phase4.py`: capability and resource-service regression tests.
- `warden_v2/verification.py`: temporary synthetic continuous verification checks.
- `warden_v2/reporting.py`: sanitized local evidence formats and baseline comparison.
- `warden_v2/cli.py`: local CLI; use `python warden.py` or `warden.cmd` on Windows.
- `warden_v2/providers.py`: explicit-file Claude Code, Codex, Gemini CLI inventories.
- `warden_v2/approvals.py`: versioned SQLite schema and approval revocation lifecycle.

## Next safe step

Build a separately deployed resource-service IPC adapter with OS-backed identity and add provider report sections/HTML assessment rendering. Do not claim OS/Docker isolation or third-party runtime compatibility until manual, recorded tests exist. Read `PHASE_6_REPORT.md`, `PHASE_6_CHECKLIST.md`, `PROGRESS.md`, and `SECURITY_GUARANTEES.md` before changing the boundary.

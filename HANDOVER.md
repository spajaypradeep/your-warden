# Handover

## Current state

Your Warden is at Phase 4. The original V1 code is untouched. Phase 2 mock core, Phase 3 real synthetic filesystem/MCP flow, and Phase 4 capability/resource-service flow coexist.

## Verified commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe demo_phase4.py
.\.venv\Scripts\python.exe mcp_phase4_client.py
.\.venv\Scripts\python.exe benchmark_phase4.py
```

Latest known Phase 4 verification: 42 passed, 1 skipped in 15.45 seconds. The skip is symbolic-link creation denied by the current Windows environment.

## Key files

- `warden_v2/gateway.py`: central decision/action path and capability issue hook.
- `warden_v2/capabilities.py`: standard Ed25519 JWT issue/verify/revocation/consumption.
- `warden_v2/resource_service.py`: independent capability check before protected filesystem read.
- `warden_v2/phase4_runtime.py`: synthetic setup; gateway identity has no root path.
- `tests/test_phase4.py`: capability and resource-service regression tests.

## Next safe step

Build a separately deployed resource-service IPC adapter with OS-backed identity and real endpoint integration. Do not claim OS/Docker isolation until a manual Windows/Docker deployment test is executed and recorded. Read `PROGRESS.md`, `SECURITY_GUARANTEES.md`, and `DOCKER_DEMO.md` before changing the boundary.

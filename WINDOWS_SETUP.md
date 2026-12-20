# Windows setup

## Prerequisite

Python 3.12 is preferred. This workstation did not have it, so V2 was verified with Python 3.13. Do not change the system-wide interpreter; create an isolated environment instead.

```powershell
cd C:\Users\AJAY PRADEEP\Documents\Codex\2026-12-20\act-as-a-principal-ai-infrastructure\outputs\your-warden-v2
& "C:\Users\AJAY PRADEEP\AppData\Local\Programs\Python\Python313\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run locally

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe demo_real.py
.\.venv\Scripts\python.exe mcp_client_demo.py
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe demo_phase4.py
.\.venv\Scripts\python.exe mcp_phase4_client.py
.\.venv\Scripts\python.exe benchmark_phase4.py
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
```

The service must remain bound to `127.0.0.1`; do not use `0.0.0.0` for this prototype. Browse `http://127.0.0.1:8001/health` for the health response. API docs are disabled intentionally to keep the surface small.

## Phase 2 compatibility keys and Phase 3 generated credentials

`student-agent-key` authenticates the synthetic student agent. `local-reviewer-key` authenticates the separate synthetic reviewer. These are documented to make the prototype reproducible, not to act as secrets. Replace the identity system before any non-demo usage.

The Phase 3 real-filesystem and MCP demonstrations do not use those keys. They generate expiring credentials locally, store only token digests, and do not print secret values. Copy `.env.example` only as a placeholder reference; do not put real credentials in source control.

To start the optional MCP server after installing dependencies:

```powershell
.\.venv\Scripts\python.exe mcp_server.py
```

It uses the same gateway and policy files. Review `LIMITATIONS.md` before connecting a real MCP host.

The official-SDK Phase 3 lifecycle demonstration is `mcp_client_demo.py`; it starts and shuts down `mcp_real_server.py` automatically over local stdio.

Phase 4 adds capability-mediated reads and uses only temporary synthetic state when started through its demos. Consult `WINDOWS_IDENTITY_GUIDE.md` before attempting any service-account or ACL deployment; no operating-system configuration is changed automatically.

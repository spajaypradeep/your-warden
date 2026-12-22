# Your Warden — local enforcement, verification, and configuration assessment prototype

Your Warden is a local, model-independent authorization prototype for AI-agent tool calls. It is intentionally separate from V1. It does not ask a model to decide whether an action is safe: a deterministic policy engine authorizes, denies, or requires a separate human approval before a protected adapter can execute.

This is a demonstrator, not a production-ready security product. It uses only synthetic files, mock HTTP receipts, mock Git receipts, SQLite, and local generated credentials for the Phase 3 real-filesystem demonstration.

## What is implemented

- Ordered, strict YAML policies with `ALLOW`, `DENY`, `REQUIRE_APPROVAL`, and default deny.
- Locally mapped trusted identities: request roles are not accepted from caller JSON.
- Canonical workspace containment checks for `filesystem.read` and `git.commit`.
- URL normalization and destination allowlists for mock `http.post`; no network requests are made.
- Request-digest-bound, expiring, single-use SQLite approvals, consumed atomically.
- Hash-chained SQLite audit records with no raw request bodies or document text.
- Local FastAPI interface and official-SDK MCP stdio server/client that use the same gateway.
- Three policy examples, real synthetic filesystem demonstration, and no LLM or paid API requirement.
- Phase 5 local verification profiles, reproducible synthetic checks, configuration fingerprints/baseline comparison, and sanitized JSON/Markdown/offline HTML evidence reports.

```mermaid
flowchart LR
  A[Agent MCP or REST request] --> I[Trusted local identity lookup]
  I --> V[Validate and canonicalize]
  V --> P[Deterministic YAML policy]
  P -->|deny| X[Audit: not executed]
  P -->|approval required| H[Independent reviewer]
  H -->|one exact approved request| P
  P -->|allow| M[Protected adapter]
  M --> L[(SQLite audit hash chain)]
```

## Quick start

```powershell
cd outputs\your-warden-v2
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe demo_real.py
.\.venv\Scripts\python.exe mcp_client_demo.py
.\.venv\Scripts\python.exe warden.py profiles list
.\.venv\Scripts\python.exe warden.py verify --profile software-agency --format html --output .\agency-evidence.html
.\.venv\Scripts\python.exe warden.py demo --output-dir .\examples\northstar
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
```

For first-time setup, see [WINDOWS_SETUP.md](WINDOWS_SETUP.md). The API uses development-only synthetic keys documented there; do not reuse them in a real deployment.

## Layout

```text
your-warden-v2/
├── app.py                 # local FastAPI interface
├── mcp_server.py          # optional FastMCP transport
├── demo.py                # seven safe synthetic scenarios
├── policies/              # three strict YAML examples
├── tests/                 # enforcement tests
└── warden_v2/
    ├── gateway.py         # sole authorization-to-execution path
    ├── policy.py          # deterministic policy engine
    ├── validation.py      # schemas, canonical paths/URLs, digests
    ├── identity.py        # trusted identity mapping
    ├── approvals.py       # atomic approval state
    ├── audit.py           # SQLite hash chain
    └── adapters.py        # mock-only adapters
```

## Security claim, precisely stated

When a request reaches this gateway and only the gateway exposes the protected adapter, a denied request does not invoke that adapter. The automated suite verifies this using adapter counters. The prototype cannot protect direct OS/network tools outside the gateway or an administrator who changes its local configuration.

## Phase 5 evidence claim

The verification CLI tests only temporary synthetic fixtures and Your Warden's own components. Its `PASS` result means the documented synthetic method observed the expected behavior; it does not certify third-party coding agents, a real customer environment, Docker runtime isolation, or operating-system containment. `UNVERIFIED` results remain deliberately visible. See [docs/PHASE_5_REPORT.md](docs/PHASE_5_REPORT.md) and [docs/CLI_GUIDE.md](docs/CLI_GUIDE.md).

## Phase 6 first-user flow

Install locally, run `warden doctor`, initialize a selected project, assess an explicitly selected provider configuration, then generate native evidence. Claude Code, Codex, and Gemini parsers describe configuration declarations only; none is a third-party runtime verification. See [QUICKSTART.md](QUICKSTART.md), [INSTALLATION.md](INSTALLATION.md), and [PHASE_6_REPORT.md](PHASE_6_REPORT.md).

## Phase 7.5 backend foundation

Version 0.7.0 adds approval lifecycle projection into the audit hash chain, a
local `/api/v1` dashboard backend, reviewer/viewer authorization, expanded CLI
commands, a synthetic Compose demonstration, package-data checks, and offline
reporting extensions. The narrow enforcement claim is unchanged: a denied
request does not invoke an adapter exposed only through Your Warden.

## Phase 8 local dashboard

The Phase 8 React dashboard is a local evidence viewer and reviewer console on
top of the existing `/api/v1` contract. It is not a second policy engine. Start
it with `./start-warden.ps1`, then open `http://127.0.0.1:5173`; stop only its
recorded child processes with `./start-warden.ps1 -Stop`. See
[FRONTEND_SETUP.md](FRONTEND_SETUP.md), [DASHBOARD_USER_GUIDE.md](DASHBOARD_USER_GUIDE.md),
and [PHASE_8_REPORT.md](PHASE_8_REPORT.md) for actual validation and limits.

## First dashboard sign-in

There is no default dashboard password. After starting the local application,
run `./.venv/Scripts/warden.exe auth setup` once in PowerShell and confirm the
prompt. It displays an expiring Reviewer credential once; reload the dashboard,
choose Reviewer, and paste it. A reviewer can subsequently issue a separate
Viewer credential. See [PHASE_8_1_AUTH_ONBOARDING.md](PHASE_8_1_AUTH_ONBOARDING.md).

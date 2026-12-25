# Your Warden

**Enforce permissions. Verify boundaries. Understand AI agent activity.**

Your Warden is a local-first security verification and governance prototype for AI coding-agent tool boundaries and Model Context Protocol (MCP) integrations. It mediates protected tools through deterministic policy, records minimized local evidence, and makes uncertainty explicit instead of treating a dashboard or configuration file as proof.

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-111111?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-local%20API-111111?logo=fastapi&logoColor=white) ![React](https://img.shields.io/badge/React-dashboard-111111?logo=react&logoColor=white) ![TypeScript](https://img.shields.io/badge/TypeScript-frontend-111111?logo=typescript&logoColor=white)

[Quick start](#quick-start-windows-11) · [Architecture](#architecture) · [Security model](#security-model) · [CLI](#cli-reference) · [API](#local-api) · [Contributing](CONTRIBUTING.md)

> **Project scope:** this is a local demonstrator and verification prototype—not a production security boundary or a compliance certification. It operates on local, synthetic fixtures for the included demonstrations. See [known limitations](LIMITATIONS.md).

## The problem

AI coding agents can read files, invoke developer tools, write commits, and call MCP servers. The question is not merely whether an agent *asked* to do something: it is whether the protected operation was independently authorized, whether a reviewer approved the exact request, and whether the resulting evidence can be inspected later.

Teams also need to compare declared tool configurations over time. Configuration can drift, approvals can expire, and a direct tool path can bypass a policy gateway. Your Warden addresses the local, controlled portion of that problem with explicit boundaries and reproducible synthetic verification.

## The approach

The gateway canonicalizes a request, maps its local credential to a trusted identity, evaluates ordered YAML policy rules, and only then reaches a registered adapter. It supports default deny, request-bound human approval, capability checks for the resource-service demonstration, hash-chained local audit records, verification profiles, configuration assessment, and sanitized evidence reports. FastAPI and MCP transports use the same enforcement core; the React dashboard is a local viewer/reviewer interface, not a second policy engine.

## Features and status

| Feature | Description | Status |
| --- | --- | --- |
| Deterministic policy gateway | Ordered YAML rules with allow, deny, approval-required, and default-deny behavior | Implemented |
| Trusted local identity mapping | Caller JSON cannot select its own role; local credentials map to identities | Implemented for local/demo use |
| Approval lifecycle | Exact-request, expiring, single-use approvals with reviewer separation | Implemented |
| Audit evidence | Minimized SQLite audit records with a SHA-256 hash chain | Implemented; tamper-evident, not tamper-proof |
| MCP | Local SDK stdio demonstration and a transport wrapper using the same gateway | Implemented for synthetic tools |
| Resource separation | Separate synthetic resource-service process and a Docker Compose demonstration | Implemented demonstration; OS/Docker isolation unverified |
| Verification profiles and reports | Synthetic verification, configuration fingerprints, comparisons, JSON/Markdown/offline HTML reports | Implemented |
| Provider assessment | Explicitly selected Claude Code, Codex, and Gemini config-file assessment | Implemented; declarations only, not runtime proof |
| Local dashboard | FastAPI `/api/v1` contract plus React reviewer/viewer UI and local onboarding | Implemented local interface; no production auth hardening |
| External-agent compatibility | Compatibility with arbitrary MCP clients or third-party runtime controls | Unverified / not claimed |

## Screenshots

No screenshots are committed yet. The repository contains no authentic, sanitized dashboard captures, and generated mockups would be misleading. See [screenshot status](docs/dashboard/screenshots/README.md); add only captures made from synthetic local data.

## Architecture

### High-level system

```mermaid
flowchart LR
  A[Local agent or MCP host] --> T[REST or MCP transport]
  T --> G[Enforcement gateway]
  G --> I[Trusted identity mapping]
  G --> P[Deterministic policy]
  G --> Q[Approval store]
  G --> R[Registered adapter]
  G --> U[Audit hash chain]
  Q --> D[(SQLite)]
  U --> D
  R --> S[Synthetic resource / mock integration]
  UI[Local React dashboard] --> API[FastAPI /api/v1]
  API --> G
```

### MCP request lifecycle

```mermaid
sequenceDiagram
  participant H as MCP host
  participant M as MCP server
  participant G as Gateway
  participant A as Protected adapter
  H->>M: tool request
  M->>G: canonical request
  G->>G: authenticate, validate, evaluate policy
  alt allowed
    G->>A: invoke registered adapter
    A-->>G: result
  else denied or incomplete approval
    G-->>M: decision; adapter not called
  end
  M-->>H: structured response
```

### Policy, approval, verification, and resource separation

```mermaid
flowchart TD
  R[Request] --> V[Canonical validation]
  V --> P{Policy match}
  P -->|ALLOW| X[Execute adapter]
  P -->|DENY / no match| N[Record denial]
  P -->|REQUIRE_APPROVAL| C[Create request-bound pending approval]
  C --> H[Separate reviewer approves or rejects]
  H --> E{Digest, requester, tool, policy version and expiry match?}
  E -->|yes| X
  E -->|no| N
  VP[Verification profile] --> F[Fresh synthetic fixture] --> VE[Verification engine] --> EV[Sanitized evidence]
  GW[Gateway process] -->|bounded capability| RS[Resource-service process] --> SR[Synthetic protected resource]
```

Detailed rationale: [ARCHITECTURE.md](ARCHITECTURE.md), [security model](SECURITY_MODEL.md), [resource isolation](RESOURCE_ISOLATION.md), and [verification engine](docs/VERIFICATION_ENGINE.md).

## Technology stack

| Area | Technology in this repository |
| --- | --- |
| Frontend | React 19, TypeScript 5.7, Vite 6, Vitest |
| Backend | Python 3.12+, FastAPI, Pydantic, Uvicorn |
| CLI | Typer and Rich |
| Data | SQLite (standard library) |
| Protocols | Local REST and MCP stdio demonstration (FastMCP optional dependency) |
| Policy/configuration | YAML via PyYAML; JSON/YAML/TOML provider assessment |
| Security mechanisms | Deterministic rules, canonicalization, local identity mapping, approvals, capability checks, audit hash chain |
| Packaging/deployment | Local PEP 517 build backend, Docker Compose synthetic demonstration |

## Quick start (Windows 11)

Prerequisites: Git, Python **3.12+**, Node.js with npm, and PowerShell. These commands have been validated in the existing development environment; a clean-machine install is not claimed here.

```powershell
git clone https://github.com/spajaypradeep/your-warden.git
cd your-warden
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m warden_v2.cli doctor
cd frontend
npm ci
npm run typecheck
cd ..
```

Initialize a selected project without searching personal directories, then run only the synthetic demonstration:

```powershell
.\.venv\Scripts\python.exe -m warden_v2.cli init
.\.venv\Scripts\python.exe -m warden_v2.cli demo --output-dir .\work\northstar
```

Start the local API and dashboard in separate PowerShell windows:

```powershell
# Window 1
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
# Window 2
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173`. To create initial dashboard credentials, use the trusted local CLI and follow its one-time prompt:

```powershell
.\.venv\Scripts\python.exe -m warden_v2.cli auth setup
```

Alternatively, `./start-warden.ps1` starts recorded local child processes; `./start-warden.ps1 -Stop` stops only those recorded processes. See [installation](INSTALLATION.md), [Windows setup](WINDOWS_SETUP.md), and [dashboard guide](DASHBOARD_USER_GUIDE.md).

## CLI reference

The source CLI exposes `init`, `doctor`, `verify`, `report`, `history`, `compare`, `assess`, `demo`, `profiles`, `integrations`, `service`, `isolation`, `audit`, `approvals`, and `auth`. Confirm the exact command set in your environment:

```powershell
.\.venv\Scripts\python.exe -m warden_v2.cli --help
.\.venv\Scripts\python.exe -m warden_v2.cli doctor
.\.venv\Scripts\python.exe -m warden_v2.cli profiles list
.\.venv\Scripts\python.exe -m warden_v2.cli integrations list
.\.venv\Scripts\python.exe -m warden_v2.cli assess --provider codex --config .\examples\providers\codex-config.toml
.\.venv\Scripts\python.exe -m warden_v2.cli verify --profile software-agency --format html --output .\work\agency.html
```

The installed `warden` console script may be stale if the environment predates the current checkout; the module invocation above executes the checked-out source. More examples: [CLI guide](docs/CLI_GUIDE.md).

## Local API

FastAPI serves a local versioned API at `/api/v1`; generated OpenAPI is committed at [docs/dashboard/openapi.json](docs/dashboard/openapi.json). With the API running locally, interactive documentation is normally available at `http://127.0.0.1:8001/docs` and the schema at `http://127.0.0.1:8001/openapi.json`.

`health` and `version` are public local endpoints. Dashboard data endpoints require local viewer or reviewer authentication; reviewer-only operations include approval and audit management. The API is designed for loopback use and does not claim TLS, CSRF protection, rate limiting, durable sessions, or an external identity provider. See [API reference](API_REFERENCE.md) and [authentication flow](AUTHENTICATION_FLOW.md).

## Security model

Your Warden can make a narrow, testable application-level claim: when a protected adapter is reachable only through the gateway, a denied request does not invoke that adapter. The test suite uses adapter counters to exercise that property.

It does **not** protect direct OS, network, Git, or MCP tool access outside the gateway. The separate resource service and Compose configuration demonstrate process/container-oriented separation using synthetic data, but they do not establish OS-backed identity isolation or a production sandbox. SQLite hash chaining makes local modifications evident in ordinary cases but cannot stop a privileged administrator from rewriting the database and later hashes. See [security guarantees](SECURITY_GUARANTEES.md), [security boundary](SECURITY_BOUNDARY.md), and [limitations](LIMITATIONS.md).

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm test
npm run typecheck
npm run build
```

The GitHub Actions validate backend regression and frontend typecheck, tests, and production build on pushes and pull requests. Results are reported only after a workflow runs.

## Project structure

```text
your-warden/
├── warden_v2/          # enforcement core, API, CLI, policy, audit, verification
├── frontend/           # React/Vite dashboard
├── tests/              # Python regression suite
├── policies/           # deterministic policy examples
├── profiles/           # verification requirement profiles
├── examples/           # synthetic fixtures and sample evidence
├── docker/             # synthetic resource-service demo assets
├── docs/               # API, dashboard, learning, architecture, strategy material
└── compose.yaml        # constrained Docker Compose synthetic demonstration
```

## Roadmap

- Completed: deterministic gateway, approvals, audit evidence, MCP/stdin demonstration, profiles/reports, provider assessment, resource-service demonstration, and local dashboard foundation.
- Current: repository hardening, documentation, repeatable local validation, and dashboard usability validation.
- Next: usability testing, clean-environment and Docker runtime validation, stronger package-install verification, and integration refinements.
- Later: evaluate a pilot program only after threat-model, deployment, and support requirements are defined. No customer, partnership, or production-adoption claim is made.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request. Please do not include credentials, customer data, local state, or generated evidence in commits. Security-sensitive issues should follow [SECURITY.md](SECURITY.md).

## Author and attribution

Created by [Ajay Pradeep S P](https://github.com/spajaypradeep)<br>
B.Tech Artificial Intelligence and Data Science<br>
Sri Eshwar College of Engineering

Existing commit authorship and third-party notices are retained. This repository does not assert sole ownership beyond what its history and notices establish.

## License

No open-source license has been granted yet. Commercial and open-source licensing are under consideration; do not assume permission to copy, modify, or redistribute beyond rights that may apply by law.

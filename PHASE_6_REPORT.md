# Phase 6 report

Phase 6 makes Your Warden installable and assessable by another developer without changing its local-first boundary. The project supplies package metadata, a console entry point, `python -m warden_v2`, source launchers, a read-only doctor, SQLite approval-schema migration, atomic approval revocation, and explicit-file configuration inventories for Claude Code, Codex, and Gemini CLI.

```mermaid
flowchart LR
  F[Explicit selected config] --> P[Provider parser]
  P --> I[Redacted declared inventory]
  V[Native synthetic verification] --> E[Evidence report]
  I --> E
  E --> R[Separate sections: component checks and configuration observations]
```

## What Your Warden can and cannot prove

It can prove selected Your Warden components behaved as expected in the recorded synthetic test scope, including approval revocation. It can describe declared configuration fields in a selected provider file. It cannot prove that the provider loaded the file, that managed/other configuration layers agree, that a third-party agent enforces a control, or that the host has OS-backed process isolation.

## Installation evidence

`pip install . --no-deps` successfully built and installed `your-warden 0.6.0` in the project venv when run outside the Codex filesystem sandbox. The installed `warden.exe --version`, `python -m warden_v2 --version`, `warden doctor`, and `warden assess` executed successfully. Inside the sandbox, pip could not write its ephemeral cache path; this is documented as an environment blocker, not hidden.

# Contributing to Your Warden

Thanks for helping improve the project. This repository is a local-first security prototype, so accuracy and conservative claims matter as much as code quality.

## Before you start

1. Read [SECURITY.md](SECURITY.md) for responsible disclosure guidance.
2. Create a branch from `main`; do not develop directly on the default branch.
3. Keep changes focused. Preserve existing policy semantics and documented limitations unless the change deliberately updates both.
4. Never commit credentials, `.env` files, local SQLite state, dashboard session data, real audit evidence, or personal files.

## Local checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm ci
npm run typecheck
npm test
npm run build
```

If a check cannot run, explain the environment blocker in the pull request. Do not claim an external product, MCP host, OS boundary, or Docker runtime has been verified unless the change includes reproducible evidence.

## Pull requests

Describe the problem, the security impact, tests run, and documentation updates. Use synthetic fixtures only. Request review before merging security-boundary, identity, approval, audit, or policy changes.

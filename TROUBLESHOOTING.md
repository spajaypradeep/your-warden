# Troubleshooting

- If `warden` is unavailable, run the venv executable, `python -m warden_v2`, or `python warden.py`.
- A provider parser requires the documented extension: JSON for Claude/Gemini and TOML for Codex.
- Exit 3 means incomplete evidence, not success; exit 1 means a declared requirement failed.
- Corrupted JSON reports are rejected; rerun the local verification.
- In the Codex sandbox, pip’s temporary wheel cache was not writable. The dependency-free local install succeeded outside that sandbox.

## Phase 7.5 local backend

- To regenerate the frontend contract, run `./.venv/Scripts/python.exe export_openapi.py`; the result is `docs/dashboard/openapi.json`.
- `warden demo full` returns exit code 1 by design because its synthetic customer report contains a visible failed control. Confirm the generated files instead of treating that status as a crash.
- If Docker reports access to `dockerDesktopLinuxEngine` denied, do not use privileged workarounds. Static Compose validation remains useful; runtime isolation is unverified until normal Desktop access is available.
- If a clean install tries to download dependencies while PyPI DNS is unavailable, use a reviewed local wheelhouse. Do not label `--no-deps` installation as a clean dependency installation.
- Run `warden isolation verify` to exercise the synthetic child-process boundary. It verifies zero additional protected reads after a denied traversal request; it does not verify Windows ACL or container isolation.

# Troubleshooting

- If `warden` is unavailable, run the venv executable, `python -m warden_v2`, or `python warden.py`.
- A provider parser requires the documented extension: JSON for Claude/Gemini and TOML for Codex.
- Exit 3 means incomplete evidence, not success; exit 1 means a declared requirement failed.
- Corrupted JSON reports are rejected; rerun the local verification.
- In the Codex sandbox, pip’s temporary wheel cache was not writable. The dependency-free local install succeeded outside that sandbox.

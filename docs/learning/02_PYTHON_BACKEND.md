# Python backend

The backend is ordinary Python modules with small classes rather than a large
framework hiding security decisions. `EnforcementGateway.handle` is the main
orchestration method; adapters implement side-effect boundaries.

- Sources: `warden_v2/`, `app.py`, `warden.py`.
- Common mistake: placing policy checks inside each adapter and creating drift.
- Debug: `python -m compileall -q warden_v2` then `pytest -q`.
- Exercise: make a toy function that returns `ALLOW` or `DENY` for a tool name.
- Interview: What benefit does dependency injection give the gateway tests?

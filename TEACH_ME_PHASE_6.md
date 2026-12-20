# Teach me Phase 6

`pyproject.toml` tells Python tools a package name, version, dependencies, and console entry point. A virtual environment is a private folder of Python packages so installing Your Warden does not change system Python. `warden_build.py` is a tiny PEP 517 build backend used only because the current offline venv lacks setuptools; normal products should prefer a maintained backend.

`warden_v2/__main__.py` makes `python -m warden_v2` call the CLI. `warden_v2/providers.py` parses JSON with `json`, YAML with PyYAML, and TOML with Python's `tomllib`; it reads but never runs settings. Provider abstraction means each parser returns the same `ConfigurationInventory` even though `approval_policy`, `permissions.deny`, and folder trust are not equivalent controls.

Approval states form a state machine: PENDING can become APPROVED, REJECTED, EXPIRED, or REVOKED; APPROVED can become CONSUMED, EXPIRED, or REVOKED. CONSUMED is historical and cannot be revoked. SQLite `BEGIN IMMEDIATE` makes competing consume/revoke transitions atomic.

Exercises: add a provider fixture; add a documented unknown-setting warning; test an expired approved revocation; render assessment HTML; add report-format migration; add a doctor check; add configuration version detection; add an approval-event export; add a non-interactive init option; add a compatibility test fixture.

Debugging: run `warden doctor`; inspect `approval_events`; pass invalid JSON; compare JSON evidence; run a parser with a wrong extension. Interview topics: wheels, entry points, TOML, state machines, schema migrations, atomic transactions, configuration precedence, redaction, drift, offline reports, and the difference between DECLARED and RUNTIME_UNVERIFIED.

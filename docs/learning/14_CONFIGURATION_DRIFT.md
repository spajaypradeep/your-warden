# Configuration drift

Drift means declared configuration or results changed over time. Your Warden
compares explicit JSON evidence exports and fingerprints configuration shape.

- Sources: `assessment.py`, `providers.py`, `reporting.py`.
- Provider parsing is declaration inventory only, never a runtime certification.
- Common mistake: scan a user's home directory for config files without consent.
- Debug: use `warden compare previous.json current.json`.
- Exercise: change a synthetic setting and interpret the comparison.
- Interview: Why separate provider observations from native verification?

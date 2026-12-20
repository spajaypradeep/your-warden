# Verification engine

The verification engine creates fresh temporary fixtures and reports PASS, FAIL,
WARNING, UNVERIFIED, or ERROR. It is outside the enforcement decision path.

- Sources: `verification.py`, `requirements.py`, `profiles/`.
- A PASS means a named local synthetic method observed expected behavior.
- Common mistake: treat coverage percentage as proof of overall security.
- Debug: `warden verify --profile software-agency`.
- Exercise: add an unsupported requirement and observe `UNVERIFIED`.
- Interview: Why are inconclusive checks not silently counted as pass?

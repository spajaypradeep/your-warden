# Founder catch-up guide

Spend about three hours daily for seven days. Use only the synthetic fixtures.
Read the matching lesson first, then change a copy or write a small independent
exercise rather than editing security code without tests.

| Day | Learn | Build independently | Check |
|---|---|---|---|
| 1 | Overview, Python, policy | a dictionary-based permission checker | deny unknown tool |
| 2 | FastAPI, authentication | one `/health` endpoint with Pydantic model | TestClient 200/422 |
| 3 | MCP, workspace rules | a one-tool MCP/static tool sketch | no direct filesystem tool |
| 4 | SQLite, approvals | pending → approved → consumed table workflow | second consume fails |
| 5 | Audit, capabilities | hash two chained events and inspect JWT claims | never print a token |
| 6 | Process/Docker/verification | run `warden isolation verify` and add one check | explain UNVERIFIED |
| 7 | API/report/packaging | add a tiny CLI command and render a safe evidence report | run tests + wheel inspect |

Recommended daily rhythm: 45 minutes reading, 90 minutes exercise, 30 minutes
debugging, 15 minutes explaining the result aloud. Keep a notebook of every
assumption: trusted identity, protected adapter, workspace root, and local admin
limitations. If a test is unclear, reduce it to a temporary directory and one
assertion before changing production-shaped code.

By the end, be able to narrate one request: a client sends a tool proposal, the
gateway authenticates a mapped identity, validation canonicalizes input, policy
decides, an approval/capability may be required, an adapter executes only after
authorization, and minimized evidence is stored. Also be able to say what the
prototype does not prove: public security, third-party runtime controls, Docker
runtime isolation, or Windows ACL isolation.

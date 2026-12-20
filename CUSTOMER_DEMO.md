# Northstar Engineering synthetic customer demo

Northstar Engineering is fictional. Every document, identity, configuration and
failure in this demo is synthetic.

```powershell
.\venv\Scripts\warden.exe demo full --output-dir .\work\northstar-phase75
```

The full demo runs agency verification, provider declaration inventory,
synthetic policy-change comparison, a child-process isolation check, approval
evidence, audit evidence, and offline reports. It deliberately includes a
synthetic FAIL/WARNING/UNVERIFIED result, so exit code 1 for the agency portion
is expected. Inspect the report rather than treating that as a crash.

## Five-minute presentation

1. Agent tools can have real side effects.
2. Policy runs before the registered adapter.
3. A denied request leaves execution count unchanged.
4. A restricted request needs independent approval and runs once.
5. Audit evidence and unverified limits remain visible.

## Fifteen-minute technical walkthrough

Cover child capability verification, transactional approval outbox, local API,
provider assessment limitations, Compose runtime blocker, tests, and dashboard
handover. Do not claim Windows ACL or Docker runtime isolation.

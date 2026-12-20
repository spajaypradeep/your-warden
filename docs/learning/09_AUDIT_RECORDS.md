# Audit records

Audit records hold minimized metadata and link each hash to the preceding hash.
They help detect many accidental changes, but a privileged local attacker can
rewrite the database and chain.

- Sources: `audit.py`, `approval_audit.py`.
- The approval outbox projects lifecycle events idempotently using `source_event_id`.
- Common mistake: store request payloads or document contents in evidence.
- Debug: `warden audit verify`; tests deliberately modify one row to show failure.
- Exercise: hash two strings where the second includes the first hash.
- Interview: What is the difference between tamper-evident and tamper-proof?

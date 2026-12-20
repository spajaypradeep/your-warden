# Database schema and recovery

Your Warden uses local SQLite only. It does not delete historical evidence.
Connections set `busy_timeout=5000`, `foreign_keys=ON`, WAL journal mode, and
`synchronous=FULL` for the approval/audit stores.

| Store | Version | Key tables | Purpose |
|---|---:|---|---|
| Approval | 3 | `approvals`, `approval_events` | request binding and durable lifecycle outbox |
| Audit | 2 | `audit_events` | minimized hash-chain evidence |
| Capability | unversioned prototype | `capability_state` | revocation and single-use state |

`approval_events` is committed in the same transaction as every transition. It
has an ordered event sequence, actor, correlation ID, previous/resulting state,
policy version, sanitized reason and projection status. The audit projector uses
the event ID as an idempotency key. If an interruption occurs after audit write
but before outbox acknowledgement, retry finds the existing audit event and does
not append a duplicate.

Back up the selected `.your-warden` data directory only while services are
stopped or with an SQLite-aware backup process. Test restoring the copy in a
separate local directory. A hash-chain mismatch means evidence has been changed
or corrupted; it does not identify an attacker and is not tamper-proof against a
privileged local administrator.

# Approval lifecycle

Approvals bind one requester, tool, canonical request digest, policy version and
expiry. They move from pending to approved, rejected, revoked, expired, or
consumed.

- Sources: `approvals.py`, `approval_audit.py`, `gateway.py`.
- A reviewer differs from a requester; consumed means a single use is finished.
- Common mistake: reuse approval after a policy change or altered arguments.
- Debug: `warden approvals show <id>` and `warden audit summary`.
- Exercise: model the transitions as a state diagram.
- Interview: Why is revocation not able to undo an already consumed operation?

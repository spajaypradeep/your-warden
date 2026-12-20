# Your Warden security boundary

```mermaid
flowchart TB
  Agent[Potentially compromised AI agent] -->|MCP or REST request| W[Your Warden]
  W --> I[Trusted local identity]
  W --> P[Deterministic policy]
  W --> A[Approval store]
  W --> L[Audit store]
  W -->|allow only| F[Registered read-only adapter]
  F --> S[Synthetic configured workspace]
  Agent -.direct unmanaged tool.-> O[Outside Your Warden boundary]
  Admin[Privileged local administrator] -.can alter local state.-> W
```

## What it protects

Your Warden makes a deterministic decision before its registered adapters run. It protects the configured synthetic workspace from path traversal, rejects unapproved types/oversize files/observed link and reparse paths, requires approval for the selected restricted document, and emits minimized audit events.

## Trusted components and required permissions

The policy file, gateway process, configured workspace root, credential store, approval authority, SQLite state, and adapter code are trusted. The process needs read access to the synthetic workspace and read/write access to its own state directory; it requires no network access and no personal-directory permission.

## What it cannot protect

It cannot block a direct filesystem, network, shell, or Git tool configured outside Your Warden; cannot defeat a local administrator; cannot promise race-free Windows path handling; and cannot make a model safe merely by scanning text. Stronger enforcement needs a separate OS account, restrictive ACLs, sandbox/container/VM isolation, a brokered/handle-based filesystem interface, protected key storage, and removal of direct tool access from the MCP client.

No universal protection or production readiness is claimed.

## Phase 4 extension

For `protected.filesystem.read`, the gateway has only a workspace label. It issues a signed capability after policy/approval; the protected service independently verifies audience, subject, resource, operation, expiry, policy version, revocation, and single use before accessing its configured root. This is an implemented code boundary, not yet an operating-system process boundary in the local runtime. See `SECURITY_GUARANTEES.md` for the implementation status table.

## Phase 5 verification extension

The verification engine is outside the authorization decision path. It constructs fresh synthetic fixtures and invokes Your Warden's own components to collect bounded evidence. It does not scan installed coding agents, personal paths, client repositories, external products, or production services. Therefore a Phase 5 PASS proves only the named local synthetic method observed the expected behavior; it neither widens the Phase 4 enforcement boundary nor proves operating-system containment. Unsupported checks remain `UNVERIFIED`.

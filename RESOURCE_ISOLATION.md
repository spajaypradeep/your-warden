# Resource isolation

## Ownership model

| Component | Trusted? | Owns protected root? | Role |
|---|---:|---:|---|
| Requesting MCP client | No | No | asks for a label/path |
| Your Warden gateway | Yes | No in Phase 4 interface | policy, approvals, capability minting, audit |
| Protected filesystem service | Yes | Yes | verifies capability and reads synthetic files |
| SQLite stores | Trusted local state | No | audit, approvals, capability replay/revocation |

The local Python demonstration is **code-level separation**, not process/OS separation: an in-process object graph can be inspected by a privileged Python caller. The Docker scaffold proposes separate containers and read-only workspace mounting but remains unvalidated. Stronger production isolation requires separate identities, a resource-service process, protected IPC/mTLS or named-pipe ACLs, and a workspace mount/ACL readable only by that service identity.

Direct terminal/filesystem/MCP tools bypass Your Warden. A host must configure only the Warden-mediated tool for the relevant resource for the claim to apply.

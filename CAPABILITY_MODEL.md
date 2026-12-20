# Capability model

Your Warden uses established `PyJWT` plus `cryptography` Ed25519 support. It does not implement a cryptographic algorithm itself.

| Claim | Meaning |
|---|---|
| `sub` | trusted requesting identity |
| `res` | exact `workspace-label/relative-path` resource |
| `op` | permitted operation, currently `read` |
| `exp` | expiration time |
| `jti` | unique capability ID |
| `pv` | policy version that authorized it |
| `aud` | intended protected filesystem service |
| `single_use` | resource service atomically consumes it |

The gateway private key stays in its generated local state file and is ignored by source control. The resource service receives only the public key. The resource service has a SQLite capability-state table for `REVOKED` and `CONSUMED` IDs.

```mermaid
sequenceDiagram
  participant G as Gateway
  participant R as Resource service
  G->>G: policy and approval succeed
  G->>R: signed capability, not a root path
  R->>R: verify EdDSA, claims, expiry and policy version
  R->>R: atomic jti state check and consume
  R->>R: read resource only after success
```

Capabilities are intentionally not returned in audit events or API results. Revocation is a resource-service authority action; this prototype exposes it to local tests/demos, not to an MCP client.

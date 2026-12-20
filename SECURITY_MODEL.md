# Security model

## Security properties demonstrated

1. **Fail closed:** malformed/unknown requests and unmatched valid requests produce `DENY`; no adapter call occurs.
2. **Trusted identity context:** request JSON does not set a role. A locally provisioned key maps to an identity and allowed workspace roots.
3. **Workspace containment:** a relative path is joined to the configured root and canonicalized with `Path.resolve`; a candidate that cannot be made relative to the root is denied before an adapter sees it.
4. **Destination restriction:** only HTTPS URLs without embedded credentials/fragments are valid. The policy allows only explicit hosts.
5. **Independent approval:** a trusted reviewer key is needed; requester and reviewer IDs must differ. An approval is exact-request, policy-version, expiry, and single-use bound.
6. **Audit minimization:** records include request digest, decision, rule, status, and safe summary metadata; they do not include raw file text or HTTP payload.

## Audit integrity

Each event hashes its fields and the prior event hash using SHA-256. `verify_chain()` detects an accidental or unsophisticated modification of an event. It is not a guarantee against a local administrator who can edit SQLite and recompute every later hash. Production designs need protected keys, signed/remote append-only storage, retention controls, and secure time/identity sources.

## Threat boundary

```mermaid
flowchart LR
  U[Untrusted agent/model output] --> G[Warden gateway]
  G -->|policy allow only| A[Registered protected mock adapter]
  G -->|deny| N[No adapter invocation]
  Admin[Local administrator] -.can reconfigure.-> G
  Direct[Unmanaged direct tool] -.outside boundary.-> OS[OS / network]
```

The implementation is model-independent because policy evaluation is data/rule based. A model may be tricked into asking for a forbidden operation, but the mock adapter remains untouched. This property assumes the protected adapter is reachable only through Warden.

## Deliberate data handling

File content is returned only from the synthetic filesystem adapter to its caller after authorization and is bounded to 4 KiB. It is not added to audit records. HTTP payloads and commit messages are represented only by SHA-256 digests in canonical arguments. The prototype has no classifier or content scanner because action authorization does not depend on model judgement.

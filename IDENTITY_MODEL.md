# Local identity model

Phase 3 uses `LocalCredentialStore` for the new real-filesystem and MCP demonstration. `provision(identity_id, ttl)` generates a high-entropy token using `secrets.token_urlsafe(32)`, returns it once to the caller, and stores only a SHA-256 digest with credential ID, identity ID, expiry, and revocation state in `local_credentials.json`.

```mermaid
flowchart LR
  P[Local provisioner] -->|one-time plaintext token| Client[Requester process]
  P -->|token digest, expiry, status| Store[Local credential file]
  Client -->|credential| Verify[Credential verification]
  Store --> Verify
  Verify -->|trusted identity only| Gateway[Your Warden gateway]
  Reviewer[Separate reviewer credential] --> Approval[Approval action]
```

Authentication answers “which configured local identity presented a valid unexpired credential?” Authorization answers “may that identity perform this exact tool request under current policy?” They are separate steps.

## Revocation and expiration

- Revoke with `LocalCredentialStore.revoke(credential_id)`. The next request fails before the gateway invokes a protected adapter.
- Expiry is checked on every authentication. Issue a new credential instead of extending a stored token.
- Store and state files are excluded by `.gitignore`. Writes use replace and attempt restrictive owner-only permissions; Windows ACL enforcement is environment-dependent, so restrict the state directory to the local user before non-demo use.

## Limits

A process that can read another process's environment or the credential file may impersonate it. Stdio MCP has no built-in peer identity binding in this demonstration; the requester credential is injected into the server process environment by its launcher and is never passed as a tool argument. Production local identity should use OS accounts, named-pipe ACLs, code signing, or mutual local authentication.

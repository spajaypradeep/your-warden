# Teach me Phase 4

Authentication answers “who are you?” Authorization answers “may you do this exact action now?” A capability is a small signed permission slip. It says which subject may read which resource, for which audience, with which operation, under which policy version, and until when. Your Warden creates it only after policy/approval succeeds. The protected service checks it again before opening a file.

An AI cannot be the sole authorizer because it can misunderstand text, be prompt-injected, or call the wrong tool. A deterministic policy and protected service do not need the model to agree: they deny an invalid capability even if the model insists.

```mermaid
flowchart LR
  AI[AI client] --> G[Gateway authorization]
  G -->|signed capability| S[Resource service]
  S -->|verify and consume| F[Least-privilege file read]
  S -->|bad capability| X[No file read]
```

Process isolation means separate programs/accounts with narrow permissions. Operating-system permissions such as NTFS ACLs decide which service account can open a directory. Docker can add process/mount isolation, but it is not magical: a bad volume mount or privileged container defeats it. Least privilege means giving the gateway no protected-workspace mount and giving the resource service no private signing key.

## Trace and debug

1. Start in `demo_phase4.py` or `mcp_phase4_server.py`.
2. `gateway.py` validates and evaluates policy.
3. `capabilities.py` issues Ed25519 JWT capability after authorization.
4. `resource_service.py` verifies/consumes it and performs the only protected read.
5. Inspect `audit.py` events by reference, not document contents.

Run `pytest -q` for regression evidence, `benchmark_phase4.py` for local timing, and `mcp_phase4_client.py` for real stdio protocol evidence.

## Interview questions

1. Why include an audience claim? It prevents a capability intended for one service being accepted by another.
2. Why include policy version? A policy change can invalidate old authority.
3. Why is `jti` needed? It gives the service a unique ID to revoke or consume once.
4. Why is a public key enough for the service? It verifies signatures without gaining ability to mint them.
5. What is replay? Reusing a captured capability; single-use storage blocks it.
6. Why are expiry and revocation both useful? Expiry limits time; revocation cancels authority early.
7. What is least privilege here? Only resource service has the workspace root.
8. Why is local object separation weaker than process isolation? Privileged code in one process can inspect its objects.
9. What security check must happen at the resource service? Capability verification before file access.
10. What does Docker not solve? Bad host mounts, privileged users, and unmanaged direct tools.

## Exercises

1. Add a `list` capability operation and ensure the resource service rejects a read capability for it.
2. Add a capability-key rotation ID and test two public keys during a migration period.
3. Implement a safe service health endpoint that reveals no file data.
4. Add a test that policy reload invalidates a queued approval and already minted capabilities.
5. Design a named-pipe authentication provider using Windows ACLs without changing the host system automatically.

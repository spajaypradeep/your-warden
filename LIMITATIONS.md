# Limitations

- This is a local prototype, not production-ready software.
- The preserved Phase 2 compatibility surface still includes static development keys. The Phase 3 real-filesystem/MCP demonstration instead uses generated, expiring local credentials, but neither mechanism is production identity proof.
- The mock adapters deliberately do not perform real HTTP requests or Git commits; therefore their security boundary does not prove a real downstream integration.
- `Path.resolve`, lstat component checks, read-only open, and fstat help block traversal, links, and observed reparse-point escapes, but they are not a replacement for OS ACLs, a sandbox, or race-free Windows filesystem handles. A malicious local administrator remains out of scope.
- The gateway cannot prevent a client that has direct access to another filesystem/network/Git tool. Deployment must expose protected tools only through Warden.
- SQLite hash chaining detects many modifications but not a privileged attacker able to rewrite the database and all subsequent hashes.
- There is no authentication rate limiting, TLS, multi-user identity provider, key rotation, encrypted storage, policy signature, concurrency load test, formal schema version migration, or dashboard.
- Policy reload is an in-memory administrative method, not a hardened management API. Invalid policies must be rejected before replacement; this prototype provides strict parsing but not signed rollout.
- The Phase 3 official SDK MCP lifecycle is tested over stdio, but only with the local synthetic tool and test client; it is not compatibility certification for every external MCP host.
- Phase 5 requirement profiles and reports are local synthetic verification artifacts, not compliance certification, penetration testing, or proof of third-party client enforcement. A profile can be valid while a requested guarantee is still `UNVERIFIED`.
- The generic configuration assessment reads only an explicitly supplied YAML/JSON file and redacts likely sensitive values. It does not understand vendor-specific semantic configuration or verify that an installed tool applied the file.
- The included Windows launcher is tested; editable packaging could not be completed in the current offline virtual environment because its build backend was unavailable. This is a distribution limitation, not a security control.

## Phase 7.5 additions

- Approval/audit projection is retry-safe, but separate SQLite files cannot form one distributed atomic transaction. A failed projection remains pending; approved adapter execution fails closed after consumption when the projection cannot complete.
- The new local API uses development identity keys or short-lived in-memory sessions. It has no TLS, persisted session store, rate limiting, CSRF protection, user management, key rotation, or hardened dashboard bootstrap.
- Docker Compose configuration was statically validated only. Docker Desktop daemon access was denied, so container build, mounts, user IDs, health checks and runtime shutdown are unverified.
- A clean virtual environment could install the local wheel with `--no-deps`, but normal dependency installation could not resolve PyPI DNS. The installed wheel was validated using the existing dependency environment outside the source directory; this is not a clean dependency-install proof.

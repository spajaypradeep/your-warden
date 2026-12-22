# Local dashboard authentication flow

The dashboard must not put requester or reviewer credentials in JavaScript.
It must not store credentials in local storage, URLs, reports, or telemetry.

1. The frontend first calls `GET /api/v1/local-session`. It only reports whether
   the existing cookie is authenticated and, if so, its trusted identity and role.
   It never creates, extends, or elevates a session.
2. A trusted local operator runs `warden auth setup` once, then issues expiring
   Viewer or Reviewer credentials through `warden auth issue --role ...`. The
   browser cannot initialize the first reviewer or issue its own credential.
3. A person with an issued local credential may bootstrap a session through
   `POST /api/v1/local-session`. The credential is supplied once in the local
   session form and is held only in React component memory while the request is
   in flight; it is neither persisted nor logged by the frontend.
4. The API creates an in-memory 30-minute `HttpOnly`, `SameSite=Strict` cookie
   and rechecks credential expiration/revocation for every cookie request.
5. The browser uses that cookie. Viewer sessions read; reviewer sessions act.

```mermaid
flowchart LR
  A[Trusted local CLI] -->|setup / issue credential| B[Digest-only credential store]
  B -->|one-time credential| C[POST local-session]
  C -->|HttpOnly session cookie| D[Local browser UI]
  D -->|cookie| E[127.0.0.1 API]
  E -->|role and revocation check| F[viewer or reviewer route]
```

This is a local development design only. The session disappears on restart.
`Secure` is false because the prototype is loopback HTTP only. No wildcard CORS
is configured. A production identity provider, TLS, CSRF strategy, durable
sessions, rate limits, and key rotation are not implemented.

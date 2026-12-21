# Local dashboard authentication flow

The dashboard must not put requester or reviewer credentials in JavaScript.
It must not store credentials in local storage, URLs, reports, or telemetry.

1. The frontend first calls `GET /api/v1/local-session`. It only reports whether
   the existing cookie is authenticated and, if so, its trusted identity and role.
   It never creates, extends, or elevates a session.
2. A person with a trusted local requester or reviewer key may bootstrap a session
   through `POST /api/v1/local-session`. The credential is supplied once in the
   local session form and is held only in React component memory while the request
   is in flight; it is neither persisted nor logged by the frontend.
3. The API creates an in-memory 30-minute `HttpOnly`, `SameSite=Strict` cookie.
4. The browser uses that cookie. Viewer sessions read; reviewer sessions act.

```mermaid
flowchart LR
  A[Trusted local CLI / companion] -->|one-time local credential| B[POST local-session]
  B -->|HttpOnly session cookie| C[Local browser UI]
  C -->|cookie| D[127.0.0.1 API]
  D -->|role check| E[viewer or reviewer route]
```

This is a local development design only. The session disappears on restart.
`Secure` is false because the prototype is loopback HTTP only. No wildcard CORS
is configured. A production identity provider, TLS, CSRF strategy, durable
sessions, rate limits, and key rotation are not implemented.

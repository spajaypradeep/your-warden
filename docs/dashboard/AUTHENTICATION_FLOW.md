# Local dashboard authentication flow

The dashboard must not put requester or reviewer credentials in JavaScript.
It must not store credentials in local storage, URLs, reports, or telemetry.

1. A trusted local caller supplies a requester or reviewer key to `POST /api/v1/local-session`.
2. The API creates an in-memory 30-minute `HttpOnly`, `SameSite=Strict` cookie.
3. The browser uses that cookie. Viewer sessions read; reviewer sessions act.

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

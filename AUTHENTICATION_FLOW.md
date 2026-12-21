# Dashboard authentication flow

The dashboard is not an account system. A trusted local user provides a
development credential once to `POST /api/v1/local-session`; the API validates
it, sets a 30-minute `HttpOnly; SameSite=Strict` loopback cookie, and returns
only role/expiry metadata. The browser then calls `GET /api/v1/local-session`
to display safe session status.

```mermaid
sequenceDiagram
  participant User as Local trusted user
  participant UI as Browser dashboard
  participant API as Loopback FastAPI
  User->>UI: one-time local credential
  UI->>API: POST local-session, appropriate header
  API->>API: trusted identity / reviewer check
  API-->>UI: HttpOnly role-bound cookie
  UI->>API: GET local-session + cookie
  API-->>UI: safe role and expiry metadata
```

The credential is React state only and cleared after successful bootstrap. It
is never in source, localStorage, a URL, telemetry, or a report. Selecting a
role in the UI does not elevate permission: only the backend validates it.
This remains local-development authentication; production identity, TLS, CSRF
hardening, session persistence, rate limiting, and key rotation are absent.

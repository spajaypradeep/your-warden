# Phase 8.1 authentication and onboarding

## Root cause fixed

The dashboard API originally authenticated against static synthetic keys in
`IdentityRegistry`. `LocalCredentialStore` already existed, but only for Phase
3/4 demos; it was not connected to the running dashboard or exposed by the CLI.
A first-time user therefore had no safe way to obtain a dashboard credential.

## New local workflow

`warden auth setup` is the only initial bootstrap. It requires confirmation in
the trusted local terminal, creates one expiring reviewer credential, stores
only its SHA-256 digest, and writes a non-secret one-time setup marker. It
cannot be rerun to replace an existing installation.

The initial reviewer uses `warden auth issue --role viewer` or `--role reviewer`
and confirms their current reviewer credential through a hidden terminal prompt.
`list`, `revoke`, and security `logout` also require that reviewer check. Raw
credentials are printed once only to the local terminal and are never committed,
written to API logs, returned by list/status, or stored by the browser.

```mermaid
sequenceDiagram
  participant O as Trusted local operator
  participant C as warden auth CLI
  participant S as Digest-only credential store
  participant B as Browser
  participant A as Local API
  O->>C: auth setup + explicit confirmation
  C->>S: create reviewer digest and setup marker
  C-->>O: one-time reviewer credential
  O->>C: issue viewer/reviewer (hidden reviewer prompt)
  C->>S: create expiring digest
  O->>B: paste issued credential once
  B->>A: loopback POST local-session
  A->>S: validate digest, expiry, and revocation
  A-->>B: HttpOnly 30-minute session cookie
```

## Commands

From the project root:

```powershell
.\.venv\Scripts\warden.exe auth setup
.\.venv\Scripts\warden.exe auth status
.\.venv\Scripts\warden.exe auth issue --role viewer
.\.venv\Scripts\warden.exe auth issue --role reviewer
.\.venv\Scripts\warden.exe auth list
.\.venv\Scripts\warden.exe auth revoke CREDENTIAL_ID
.\.venv\Scripts\warden.exe auth logout CREDENTIAL_ID
```

The final two commands ask for a current reviewer credential but accept a
credential ID, never a token. Revocation invalidates a matching browser session
on its next request. Browser sign-out clears only the HttpOnly session cookie.

## Isolated demo

Run `./start-warden.ps1 -Demo` to start a separate state directory containing
only backend-generated Northstar synthetic verification, approval, audit,
assessment, and report records. Its `Explore Demo` entry creates a viewer-only
demo session. Normal credentials and normal state are not read, and reviewer
operations remain unavailable. Stop it with `./start-warden.ps1 -Demo -Stop`.

## Limits

This is local development authentication, not production identity management.
Windows ACL enforcement, OS-user binding, TLS, CSRF protection, durable browser
sessions, credential rotation, and multi-user deployment are still not provided.

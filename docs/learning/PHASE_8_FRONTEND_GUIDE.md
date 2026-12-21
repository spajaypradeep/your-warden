# Phase 8 frontend learning guide

This guide follows one request through the dashboard. It assumes first-year
engineering knowledge: a browser displays a page, an API is a program the page
can ask for data, and a database stores records.

```mermaid
sequenceDiagram
  participant P as Person
  participant R as React page
  participant C as typed API client
  participant A as FastAPI
  participant G as Existing gateway
  P->>R: Select approval and approve/reject
  R->>C: approvalAction(id, action, reason)
  C->>A: POST with HttpOnly session cookie
  A->>A: Check trusted reviewer session
  A->>G: apply lifecycle operation
  G-->>A: durable decision/audit outcome
  A-->>C: sanitized JSON
  C-->>R: invalidate/refetch visible evidence
```

## Building blocks

- **Component:** a reusable UI function. `StatusBadge` turns a status such as
  `PASS` or `DENY` into consistent text, icon, and colour.
- **Props:** inputs to a component. `MetricCard` receives a label and value.
- **State:** information that may change while a page is open, such as the
  selected approval in a drawer.
- **Hook:** a React helper. `useQuery` fetches, caches, retries, and exposes
  loading/error states; `useMutation` handles an operation that changes data.
- **Context:** shared state. The session context asks the backend which role is
  authenticated; the preference context stores only display choices locally.
- **Route:** a URL-to-page mapping. React Router maps `/audit` to the audit
  explorer without putting policy logic in the browser.

## Why independent enforcement matters

The UI can request `POST /approvals/{id}/approve`, but it cannot change a
policy verdict in JavaScript. The FastAPI API identifies the local reviewer
from an HttpOnly cookie and the gateway remains the sole policy-to-adapter
path. If somebody edits a browser page, the API still rechecks their session;
if a request is denied, the protected adapter must not run.

## Repository tour

| Location | Purpose |
| --- | --- |
| `frontend/src/App.tsx` | shell, navigation, route map, command palette |
| `frontend/src/features/pages.tsx` | endpoint-backed pages and form flows |
| `frontend/src/api/client.ts` | typed fetch wrapper, cookie use, timeout, safe error text |
| `frontend/src/providers/session.tsx` | read/bootstrap a local session |
| `frontend/src/components/` | reusable status, error, evidence, and chart components |
| `frontend/src/styles/` | design tokens and responsive CSS |
| `warden_v2/api.py` | source of truth for every UI operation |

## Run and debug

```powershell
cd outputs\your-warden-v2
.\start-warden.ps1
# Visit http://127.0.0.1:5173
# Stop only processes this launcher created:
.\start-warden.ps1 -Stop
```

For separate processes, run the FastAPI command in one terminal and `npm run
dev` inside `frontend` in another. The Vite proxy sends `/api` to port 8001, so
the browser can use the same loopback origin. In browser developer tools, use
Network to inspect route, status code, and sanitized response; use React DevTools
to inspect props/state. Never paste a real credential into a console or commit
one into a fixture.

## Practical exercises

1. Add a harmless label to a `MetricCard` and run `npm run typecheck`.
2. Temporarily stop the API and observe the error state; restore it and use retry.
3. Run a synthetic verification, then inspect its evidence drawer.
4. Change only a colour token in `tokens.css` and compare dark/light themes.
5. Add a status to the badge mapping and write a component test first.
6. Use the mobile device emulator at 720px and verify navigation remains usable.
7. Read the OpenAPI entry before adding an API method; do not guess fields.
8. Trace an approval from list item to mutation to backend audit record.
9. Add a mock `fetch` test for an API error without sending a real request.
10. Explain why localStorage is used for theme but not for the session cookie.

## Questions to ask in review

1. Does this page display server evidence, or does it invent a security score?
2. Does a privileged button merely hide for viewers, or does the API also reject viewers?
3. Is an error response safe to show without leaking a request body or key?
4. Does a table work on a small screen?
5. Can an unavailable API be distinguished from an empty dataset?
6. Does the test prove behaviour rather than only a snapshot?
7. What remains unverified in a normal Windows environment?
8. Which claim belongs in documentation rather than UI copy?

## Five-day study plan

Day 1: React components, props, routes, and CSS tokens. Day 2: fetch, JSON,
HTTP status, and the typed client. Day 3: TanStack Query, errors, mutations,
and tests. Day 4: sessions, backend role checks, audit evidence, and threat
boundaries. Day 5: use the launcher, run the full test/build commands, inspect
OpenAPI, and perform visual QA on a normal workstation.

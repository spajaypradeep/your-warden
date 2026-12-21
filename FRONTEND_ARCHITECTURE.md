# Frontend architecture

`frontend/` is a strict TypeScript React/Vite application. Its browser-facing
API client is intentionally thin: it calls the existing `/api/v1` FastAPI
contract and never evaluates policy, approves a request, or executes a tool.

```mermaid
flowchart LR
  UI[React routes and reusable components] --> Query[TanStack Query]
  Query --> Client[Typed fetch client]
  Client -->|HttpOnly cookie, Vite proxy| API[FastAPI /api/v1]
  API --> Core[Existing policy, approval, audit and verification core]
```

`providers/session.tsx` bootstraps only a backend-authorised local cookie.
`providers/preferences.tsx` stores non-sensitive presentation choices in
localStorage. `features/pages.tsx` renders endpoint-backed states; JSON is only
available in expandable evidence viewers. `styles/tokens.css` owns the design
tokens, while `styles/app.css` owns responsive layout behavior.

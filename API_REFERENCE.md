# API reference

The local dashboard API is versioned at `/api/v1/`; the generated specification
is [docs/dashboard/openapi.json](docs/dashboard/openapi.json). Bind Uvicorn to
`127.0.0.1` only.

```powershell
.\venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
```

Public: `GET health`, `GET version`. Viewer: system, overview, verifications,
profiles, integrations, reports, history, isolation. Reviewer: policies,
approvals, audit, assessment creation, verification creation. Pagination uses
`limit` and `offset`; audit also accepts `approval_id`, `decision`, and
`tool_name` filters. Errors return a sanitized `error`, `message`, and
`request_id` envelope. See the dashboard contract for session details.

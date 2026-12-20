# Frontend integration notes

Use [openapi.json](openapi.json) as the endpoint source. Generate TypeScript
types locally in Phase 8 if desired; [DATA_MODELS.md](DATA_MODELS.md) is already
TypeScript-compatible guidance.

```powershell
.\venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
```

Call only `http://127.0.0.1:8001/api/v1/` and use `credentials: "include"` after
a local session is created. Do not use wildcard CORS, local-storage secrets, or
an API URL supplied by an agent. Render evidence as text; never insert imported
HTML directly.

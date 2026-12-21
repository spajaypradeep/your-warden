# Frontend setup (Windows)

With the checked-out dependencies already present, validate without an install:

```powershell
cd frontend
npm run typecheck
npm test -- --run
npm run build
```

For a fresh, trusted clone, use the committed lockfile (`npm ci`) only when the
package registry is reachable; do not add optional packages as part of startup.

For development, start the FastAPI backend from the project root, then Vite:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to the loopback backend, so
the browser uses the existing HttpOnly cookie without enabling permissive CORS.
Use a credential already issued by the local demonstrator; the UI never embeds
or persists it.

The project-root launcher starts these two local processes and records only its
own process IDs for safe stopping:

```powershell
cd ..
.\start-warden.ps1
.\start-warden.ps1 -Stop
```

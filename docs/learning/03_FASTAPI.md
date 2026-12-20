# FastAPI

FastAPI turns validated Pydantic requests into local HTTP routes. In this
project `create_app` adapts the existing core; it does not contain another
policy engine.

- Sources: `warden_v2/api.py`, `app.py`.
- Example: `GET /api/v1/health` needs no identity; approval actions need reviewer auth.
- Common mistake: accepting a filesystem path from a browser request.
- Debug: `uvicorn app:app --host 127.0.0.1 --port 8001` and open `/api/v1/docs`.
- Exercise: add a read-only typed health field and test it with `TestClient`.
- Interview: Why should API handlers call domain services instead of copying rules?

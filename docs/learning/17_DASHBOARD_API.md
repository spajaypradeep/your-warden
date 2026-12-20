# Dashboard API

The dashboard API is a local FastAPI adapter over real domain objects and local
evidence. It offers versioned paths, request IDs, role checks and pagination.

- Sources: `api.py`, `docs/dashboard/`, `export_openapi.py`.
- Run: `python export_openapi.py` after changing routes.
- Common mistake: duplicate policy logic in a route handler.
- Debug: open `/api/v1/docs` while the local server runs.
- Exercise: add a read-only endpoint with a Pydantic response model.
- Interview: Why should an empty store produce an empty response instead of sample data?

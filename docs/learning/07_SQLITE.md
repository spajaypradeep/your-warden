# SQLite

SQLite is a small database stored in one file. This project uses transactions so
two approval consumers cannot both win.

- Sources: `approvals.py`, `audit.py`, `capabilities.py`.
- `BEGIN IMMEDIATE` reserves a write transaction before checking state.
- Common mistake: update a status without recording the matching event.
- Debug: inspect a temporary test database, never a personal database.
- Exercise: write a table with `id`, `status`, and an atomic status update.
- Interview: Why is SQLite suitable for this local prototype but not proof of distributed consensus?

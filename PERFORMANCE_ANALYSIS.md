# Performance analysis

## Phase 3 baseline versus Phase 4

| Metric | Phase 3 median | Phase 4 median | Interpretation |
|---|---:|---:|---|
| Policy evaluation | 0.0069 ms | 0.0023 ms | Different rule/input mix; not an optimization claim |
| Gateway filesystem read | 27.4078 ms | 27.5633 ms | Capability verification kept end-to-end cost comparable locally |
| Audit record | 24.4348 ms | 9.9164 ms | Run-to-run disk/cache variation; no durability setting was removed |
| MCP | 71.0 ms persistent server | 1327.021 ms process lifecycle | Not comparable: Phase 4 measure includes subprocess startup/shutdown |

Phase 4 additionally measured validation at 0.0258 ms median, SQLite connect/close at 0.2209 ms, and a SQLite `BEGIN IMMEDIATE` / query / commit transaction at 0.3058 ms. Full p95 figures and environment are reported below.

| Phase 4 measurement | p95 |
|---|---:|
| Policy evaluation | 0.0031 ms |
| File validation | 0.0352 ms |
| Database connect/close | 0.4864 ms |
| Database transaction | 0.6926 ms |
| Audit record | 13.7397 ms |
| Capability-mediated resource read | 33.6202 ms |
| MCP process lifecycle | 1417.2726 ms |

Safe future optimizations: reuse a carefully configured SQLite connection pool per service, batch non-security analytics separately from authorization audit commits, keep a persistent MCP server process, and profile filesystem/antivirus effects. Do not remove transaction boundaries, signature verification, capability consumption, or audit recording to improve these numbers.

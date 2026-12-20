# Process isolation

The Phase 7 service runs in a child Python process and owns a synthetic
workspace. The gateway communicates over authenticated localhost HTTP.

- Sources: `isolated_service.py`, `resource_service_process.py`, `phase7_runtime.py`.
- Trace: gateway capability → child verification → bounded filesystem adapter.
- Common mistake: call this OS account isolation; both processes use the same account.
- Debug: `warden isolation verify`.
- Exercise: explain why a separate process can still be weak without ACLs.
- Interview: Which checks are repeated by the resource service?

# Backend release checklist

- [x] Phase 7 regression baseline recorded.
- [x] Approval lifecycle projection uses durable outbox/idempotency.
- [x] API does not accept arbitrary tool filesystem paths.
- [x] API has local viewer/reviewer authorization and bounded pagination.
- [x] OpenAPI exported from the real app.
- [x] Compose config statically validated with synthetic mounts only.
- [x] Wheel contains required profile/policy/example data.
- [ ] Docker image/build/run evidence (environment blocked).
- [ ] Clean dependency download/install (PyPI DNS blocked).
- [ ] Windows service identity/ACL evidence (administrator action not authorised).
- [ ] Public deployment, cloud telemetry, or production-readiness claim (out of scope).

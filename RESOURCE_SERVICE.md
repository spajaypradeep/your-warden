# Resource service

Run only through the Phase 7 runtime/test; it creates temporary credentials, a synthetic workspace, a temporary public key, and a localhost port. It never mounts or discovers personal files. The child permits `GET /health`, `POST /v1/read`, and authenticated `POST /shutdown`. All endpoints require the temporary service credential. The read endpoint additionally requires a signed capability and correlation ID.

This is process separation and application authentication, not OS account separation, TLS, or a production RPC protocol.

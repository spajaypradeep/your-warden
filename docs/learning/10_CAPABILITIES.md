# Capabilities

A capability is a signed, short-lived permission for one resource operation.
The gateway issues it after policy/approval; the resource service verifies it
again before reading a file.

- Sources: `capabilities.py`, `resource_service.py`, `gateway.py`.
- Claims bind subject, resource, operation, audience, expiry, policy version and use count.
- Common mistake: trust a capability without checking its audience or replay state.
- Debug: run Phase 4 tests for forged, expired, revoked and replayed tokens.
- Exercise: list the claims needed for a one-time image-read capability.
- Interview: Why is an independently checked capability stronger than a gateway flag?

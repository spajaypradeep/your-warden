# Docker

Docker packages services with their dependencies. The Compose demo separates a
gateway, a resource service, and a client using synthetic data only.

- Sources: `compose.yaml`, `Dockerfile`, `docker/`.
- The resource service alone receives the read-only protected mount.
- Common mistake: equate Compose configuration with verified container isolation.
- Debug: `docker compose --profile demo config`.
- Exercise: find the mount each service can see.
- Interview: Why is an internal network useful but not a complete authorization control?

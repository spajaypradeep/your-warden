# Optional Docker demonstration

`Dockerfile` and `docker-compose.phase4.yml` are an isolation **scaffold**, not a validated deployment. They use Python 3.13 slim, a non-root UID, read-only root filesystems, dropped Linux capabilities, `no-new-privileges`, tmpfs `/tmp`, named state volumes, and a read-only bind mount containing only synthetic documents.

Docker 29.8.1 was available in this environment and `docker compose -f docker-compose.phase4.yml config` completed successfully. Containers were not built or started, so resource-service networking, UID behavior, mount enforcement, and the complete runtime flow remain untested. Do not claim container isolation based on configuration validation alone.

Before manual execution, inspect and adapt the compose file. A complete deployment still needs gateway-to-resource-service IPC, public-key distribution, service health checks, resource-service request routing, pinned dependency images, and a review of Docker Desktop Windows file-sharing behavior. The current local Phase 4 runtime is the tested reference implementation; the Compose layout illustrates the intended stronger process/mount boundary.

```mermaid
flowchart LR
  Host[MCP host] --> G[Gateway container]
  G --> R[Resource service container]
  R -->|read-only mount| W[Synthetic workspace]
```

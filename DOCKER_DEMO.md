# Docker synthetic isolation demonstration

`compose.yaml` defines a short-lived volume initializer, gateway, resource
service, and demo client. All data is synthetic. No service exposes a host port.

```mermaid
flowchart LR
  C[Demo client] --> G[Gateway: policy + approval + capability]
  G --> R[Resource service: independent capability check]
  R -->|read-only bind mount| W[Synthetic text workspace]
  G --> A[(Gateway state volume)]
```

Only `warden-resource` receives `./docker/synthetic-protected-workspace`, as a
read-only bind mount. `warden-gateway` has no protected-workspace mount. The
application containers use UID 10001, read-only roots, dropped capabilities,
`no-new-privileges`, bounded tmpfs, CPU/memory limits, and an internal network.
There are no host ports, privileged containers, host networking, Docker socket
mounts, or personal paths. A root-owned initializer only prepares named volumes.

```powershell
docker compose -f compose.yaml --profile demo config
docker compose -f compose.yaml --profile demo up --build --abort-on-container-exit --exit-code-from warden-demo-client
docker compose -f compose.yaml ps
docker compose -f compose.yaml logs warden-demo-client
docker compose -f compose.yaml down --volumes
```

The demo client checks an allowed synthetic read, escaped-path denial with no
extra adapter execution, pending human approval, approved restricted read, and
the gateway audit chain. The source tokens are clearly labelled synthetic; the
resource bearer token is generated per run into an internal control volume.

Actual Phase 7.5 status: `docker compose -f compose.yaml --profile demo config`
passed. Docker 29.8.1 was installed, but `docker info` could not access the
Docker Desktop Linux-engine named pipe. Images were not built or started here.
Runtime network, UID, mount, healthcheck, and shutdown claims are therefore
**UNVERIFIED**, not production guarantees.

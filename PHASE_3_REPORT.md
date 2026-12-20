# Your Warden — Phase 3 report

Phase 3 adds a read-only real filesystem adapter over a dedicated synthetic workspace, generated and expiring local credentials, an official Python MCP SDK stdio server, and an independent MCP client. V1 and the Phase 2 mock adapters remain intact.

## Delivered behavior

- `RealFilesystemAdapter` reads only configured synthetic workspace files and never discovers personal folders.
- `filesystem.read` continues through `EnforcementGateway.handle`; no policy is duplicated in the adapter or MCP transport.
- The adapter permits only regular UTF-8 `.txt` and `.md` files up to 4 KiB in the Phase 3 profile; it rejects missing, unsupported, oversized, link, and observed Windows reparse-point paths.
- `LocalCredentialStore` generates high-entropy tokens, persists only SHA-256 token digests, supports expiry/revocation, and separates requester from reviewer identity.
- `mcp_real_server.py` exposes one deliberately bounded tool over stdio. `mcp_client_demo.py` uses `ClientSession`, `stdio_client`, tool discovery, initialization, structured calls, and context-manager shutdown from the official `mcp` package.

```mermaid
sequenceDiagram
  participant C as MCP client
  participant S as Your Warden MCP server
  participant G as Gateway
  participant P as Policy engine
  participant F as Read-only filesystem adapter
  C->>S: initialize and tools/list
  C->>S: read_synthetic_document
  S->>G: authenticated ToolRequest
  G->>P: deterministic decision
  P-->>G: allow/deny/approval
  G->>F: only after authorization
  F-->>G: bounded UTF-8 text or failure
  G-->>S: structured decision and audit reference
  S-->>C: MCP structured result
```

## Evidence

`demo_real.py` completed eight synthetic scenarios. It executed the approved document once, the approved restricted document once after approval, and did not add filesystem successful-read counts for denied, expired, or repeated prohibited attempts. The audit check confirmed document contents were absent and the hash chain was valid.

The final full suite result after Phase 3 is **28 passed, 1 skipped in 12.29 seconds**. The skip is a Windows symlink test when the current environment lacks permission to create a symbolic link; reparse/link rejection remains implemented and documented. See `TEST_REPORT.md` for the earlier Phase 2 result and rerun `pytest -q` for the current result.

## Design conclusion

The security property is deliberately narrow: if a request reaches Your Warden and a protected adapter is exposed only through Your Warden, denied requests do not invoke it. This does not secure direct unmanaged local tools or a hostile local administrator.

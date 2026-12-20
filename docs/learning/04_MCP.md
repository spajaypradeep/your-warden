# MCP

MCP is a protocol for a host to discover and call tools. It does not itself
authorize a tool. Your Warden's MCP examples call the same gateway used by REST.

- Sources: `mcp_server.py`, `mcp_real_server.py`, `mcp_phase4_server.py`.
- Lifecycle: MCP call → trusted session → gateway → bounded response.
- Common mistake: exposing a direct filesystem tool next to a mediated one.
- Debug: run `mcp_phase4_client.py` with synthetic state only.
- Exercise: describe a one-tool MCP server that only returns a static string.
- Interview: What remains the same when REST is replaced by MCP transport?

# MCP end-to-end integration

MCP is a protocol between a **client** (an AI host or the independent demonstration client) and a **server** (a process advertising tools). It is not merely a Python import. Phase 3 uses the official `mcp` Python SDK over stdio.

`mcp_client_demo.py` starts `mcp_real_server.py` as a subprocess, establishes stdio streams, creates `ClientSession`, sends initialization, calls `list_tools`, then calls `read_synthetic_document`. The server runs `FastMCP` from `mcp.server.fastmcp`, authenticates the launcher-provided local credential, and uses the existing gateway. Context managers close the session and terminate the server subprocess on exit.

Only one bounded filesystem-read tool is advertised; no HTTP, Git, or approval tool is exposed to this MCP demonstration. The response has a Pydantic structured schema containing decision, rule ID, execution status, audit reference, optional approval ID, and an authentication error shape.

Run it:

```powershell
.\.venv\Scripts\python.exe mcp_client_demo.py
```

Actual verified output included tool discovery `['read_synthetic_document']`, `EXECUTED`, and `ALLOW`. The test suite additionally exercises invalid local credentials and receives a structured authentication failure through the protocol.

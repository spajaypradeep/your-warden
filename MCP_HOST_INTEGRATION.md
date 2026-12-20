# MCP host integration

Your Warden Phase 4 server is a local stdio MCP server. A host must be configured to expose only `mcp_phase4_server.py`; do not also configure a direct filesystem or terminal server for the same protected resource.

Example shape for a host that supports `mcpServers` configuration (replace placeholders; do not copy credentials into source control):

```json
{
  "mcpServers": {
    "your-warden": {
      "command": "C:\\path\\to\\your-warden-v2\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\your-warden-v2\\mcp_phase4_server.py"],
      "env": {
        "YOUR_WARDEN_PHASE4_STATE_DIR": "C:\\approved\\warden-state",
        "YOUR_WARDEN_PHASE4_REQUEST_TOKEN": "provision-outside-config-source-control"
      }
    }
  }
}
```

Use absolute paths. Keep stdout reserved for MCP protocol traffic. Restart the host after changing its configuration. The official MCP Python SDK documents that a local stdio host launches the server as a subprocess and communicates on stdin/stdout; see [official real-host guidance](https://py.sdk.modelcontextprotocol.io/get-started/real-host/) and [stdio transport documentation](https://py.sdk.modelcontextprotocol.io/client/transports/).

This project tested its independent Python MCP client, not Claude Desktop, Cursor, VS Code, or another installed host. Those client integrations are therefore configuration examples, not compatibility claims. Any host with independent filesystem/terminal access can bypass Your Warden unless those direct tools are omitted or constrained.

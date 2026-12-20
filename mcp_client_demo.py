"""Independent official-SDK MCP client; it calls the server over stdio, not Python functions."""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from warden_v2.real_runtime import open_real_runtime


async def run_client(state_dir: Path, requester_token: str) -> dict:
    environment = dict(os.environ)
    environment.update({"YOUR_WARDEN_STATE_DIR": str(state_dir), "YOUR_WARDEN_REQUEST_TOKEN": requester_token})
    parameters = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("mcp_real_server.py"))],
                                      cwd=str(Path(__file__).parent), env=environment)
    async with stdio_client(parameters) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            response = await session.call_tool("read_synthetic_document", {"session_id": "mcp-client-session", "workspace": "phase3-workspace", "relative_path": "approved_document.txt"})
            return {"discovered_tools": [tool.name for tool in tools.tools], "response": response.structuredContent}


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="your-warden-mcp-") as temp:
        state_dir = Path(temp)
        _gateway, credentials, _workspace = open_real_runtime(state_dir)
        _credential_id, requester_token = credentials.provision("phase3-agent", ttl_seconds=300)
        outcome = asyncio.run(run_client(state_dir, requester_token))
        print("Discovered tools:", outcome["discovered_tools"])
        print("MCP execution status:", outcome["response"].get("execution_status"))
        print("MCP decision:", outcome["response"].get("decision"))


if __name__ == "__main__":
    main()

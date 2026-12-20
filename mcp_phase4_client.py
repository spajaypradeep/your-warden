"""Independent official-SDK client for Phase 4 capability mediated resource reads."""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from warden_v2.phase4_runtime import open_phase4_runtime


async def run_phase4_client(state_dir: Path, token: str) -> dict:
    environment = dict(os.environ)
    environment.update({"YOUR_WARDEN_PHASE4_STATE_DIR": str(state_dir), "YOUR_WARDEN_PHASE4_REQUEST_TOKEN": token})
    params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("mcp_phase4_server.py"))], cwd=str(Path(__file__).parent), env=environment)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            response = await session.call_tool("read_protected_document", {"session_id": "phase4-mcp-client", "workspace": "protected-workspace", "relative_path": "approved.txt"})
            return {"tools": [tool.name for tool in tools.tools], "response": response.structuredContent}


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="your-warden-phase4-mcp-") as temp:
        _gateway, credentials, _service = open_phase4_runtime(Path(temp))
        _credential_id, token = credentials.provision("phase4-agent", 300)
        outcome = asyncio.run(run_phase4_client(Path(temp), token))
        print("Discovered tools:", outcome["tools"])
        print("Decision:", outcome["response"].get("decision"), "Execution:", outcome["response"].get("execution_status"))


if __name__ == "__main__":
    main()

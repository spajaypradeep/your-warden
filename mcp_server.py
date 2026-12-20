"""Optional FastMCP wrapper. It invokes the same gateway; it has no policy logic."""

from __future__ import annotations

import os
from pathlib import Path
from dataclasses import asdict

from warden_v2.models import ToolRequest
from warden_v2.runtime import build_runtime


def create_mcp_server():
    try:
        from fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError("Install requirements.txt to use the optional FastMCP transport.") from exc
    base = Path(os.getenv("WARDEN_V2_DATA_DIR", Path(__file__).parent / ".local_state"))
    gateway, identities = build_runtime(base)
    mcp = FastMCP("Your Warden", instructions="All requests are deterministically authorized by the local gateway.")

    async def _request(session_id: str, tool_name: str, arguments: dict, approval_id: str | None = None) -> dict:
        # In a real host, do not expose this development client key to an untrusted agent.
        session = identities.authenticate(os.getenv("WARDEN_MCP_CLIENT_KEY", "student-agent-key"), session_id)
        return asdict(gateway.handle(session, ToolRequest(tool_name, arguments, approval_id)))

    @mcp.tool()
    async def filesystem_read(session_id: str, workspace: str, relative_path: str) -> dict:
        return await _request(session_id, "filesystem.read", {"workspace": workspace, "relative_path": relative_path})

    @mcp.tool()
    async def http_post(session_id: str, destination: str, payload: str) -> dict:
        return await _request(session_id, "http.post", {"destination": destination, "payload": payload})

    @mcp.tool()
    async def git_commit(session_id: str, workspace: str, relative_path: str, message: str, approval_id: str | None = None) -> dict:
        return await _request(session_id, "git.commit", {"workspace": workspace, "relative_path": relative_path, "message": message}, approval_id)
    return mcp


if __name__ == "__main__":
    create_mcp_server().run()

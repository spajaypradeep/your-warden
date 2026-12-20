"""Official Python MCP SDK stdio server for the Phase 3 synthetic filesystem demo."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

from warden_v2.identity import IdentityError
from warden_v2.models import ToolRequest
from warden_v2.real_runtime import open_real_runtime

state_dir = os.environ.get("YOUR_WARDEN_STATE_DIR")
if not state_dir:
    raise RuntimeError("YOUR_WARDEN_STATE_DIR is required for the local stdio demonstration.")
gateway, credentials, _workspace = open_real_runtime(Path(state_dir))
mcp = FastMCP("Your Warden", instructions="Your Warden independently authorizes every exposed filesystem read.")


class MCPToolResponse(BaseModel):
    ok: bool
    decision: str | None = None
    rule_id: str | None = None
    explanation: str | None = None
    execution_status: str | None = None
    audit_event_id: str | None = None
    approval_id: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    detail: str | None = None


@mcp.tool(structured_output=True)
async def read_synthetic_document(session_id: str, workspace: str, relative_path: str, approval_id: str | None = None) -> MCPToolResponse:
    """Read an authorized synthetic document through Your Warden's central gateway."""
    try:
        session = credentials.authenticate(os.environ.get("YOUR_WARDEN_REQUEST_TOKEN"), session_id)
    except IdentityError as exc:
        return MCPToolResponse(ok=False, error="authentication_failed", detail=str(exc))
    result = gateway.handle(session, ToolRequest("filesystem.read", {"workspace": workspace, "relative_path": relative_path}, approval_id))
    return MCPToolResponse(ok=result.execution_status.value == "EXECUTED", decision=result.decision.effect.value,
                           rule_id=result.decision.rule_id, explanation=result.explanation,
                           execution_status=result.execution_status.value, audit_event_id=result.audit_event_id,
                           approval_id=result.approval_id, result=dict(result.result or {}))


if __name__ == "__main__":
    mcp.run(transport="stdio")

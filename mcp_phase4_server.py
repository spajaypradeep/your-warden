"""Phase 4 MCP server: client sees labels only; service owns protected root."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

from warden_v2.identity import IdentityError
from warden_v2.models import ToolRequest
from warden_v2.phase4_runtime import open_phase4_runtime


class ProtectedReadResponse(BaseModel):
    ok: bool
    decision: str | None = None
    rule_id: str | None = None
    execution_status: str | None = None
    audit_event_id: str | None = None
    approval_id: str | None = None
    error: str | None = None
    result: dict[str, Any] | None = None


state_dir = os.environ.get("YOUR_WARDEN_PHASE4_STATE_DIR")
if not state_dir:
    raise RuntimeError("YOUR_WARDEN_PHASE4_STATE_DIR is required.")
gateway, credentials, _service = open_phase4_runtime(Path(state_dir))
mcp = FastMCP("Your Warden", instructions="Only Your Warden mediated protected-resource reads are exposed.")


@mcp.tool(structured_output=True)
async def read_protected_document(session_id: str, workspace: str, relative_path: str, approval_id: str | None = None) -> ProtectedReadResponse:
    try:
        session = credentials.authenticate(os.environ.get("YOUR_WARDEN_PHASE4_REQUEST_TOKEN"), session_id)
    except IdentityError:
        return ProtectedReadResponse(ok=False, error="authentication_failed")
    result = gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": workspace, "relative_path": relative_path}, approval_id))
    return ProtectedReadResponse(ok=result.execution_status.value == "EXECUTED", decision=result.decision.effect.value,
        rule_id=result.decision.rule_id, execution_status=result.execution_status.value, audit_event_id=result.audit_event_id,
        approval_id=result.approval_id, result=dict(result.result or {}))


if __name__ == "__main__":
    mcp.run(transport="stdio")

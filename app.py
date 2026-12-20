"""Local-only FastAPI interface over the single enforcement gateway."""

from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from warden_v2.identity import IdentityError
from warden_v2.models import ToolRequest
from warden_v2.runtime import build_runtime

BASE_DIR = Path(os.getenv("WARDEN_V2_DATA_DIR", Path(__file__).parent / ".local_state"))
gateway, identities = build_runtime(BASE_DIR)
app = FastAPI(title="Your Warden", version="0.2.0", docs_url=None, redoc_url=None)


class ToolRequestBody(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    tool_name: str = Field(min_length=1, max_length=100)
    arguments: dict[str, Any]
    approval_id: str | None = None


class ApprovalAction(BaseModel):
    session_id: str = Field(default="local-review")
    reason: str = Field(default="Reviewed locally", max_length=200)


def _agent_session(key: str | None, session_id: str):
    try:
        return identities.authenticate(key, session_id)
    except IdentityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


def _reviewer(key: str | None):
    try:
        return identities.authenticate_approver(key)
    except IdentityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "bind_recommendation": "localhost only"}


@app.post("/tools/request")
def tool_request(body: ToolRequestBody, x_warden_client_key: str | None = Header(default=None)) -> dict[str, Any]:
    session = _agent_session(x_warden_client_key, body.session_id)
    result = gateway.handle(session, ToolRequest(body.tool_name, body.arguments, body.approval_id))
    return asdict(result)


@app.get("/approvals")
def list_approvals(x_warden_approval_key: str | None = Header(default=None)) -> list[dict[str, Any]]:
    _reviewer(x_warden_approval_key)
    return gateway.approvals.list()


@app.post("/approvals/{approval_id}/approve")
def approve(approval_id: str, body: ApprovalAction, x_warden_approval_key: str | None = Header(default=None)) -> dict[str, bool]:
    reviewer = _reviewer(x_warden_approval_key)
    rows = {item["approval_id"]: item for item in gateway.approvals.list()}
    row = rows.get(approval_id)
    if not row:
        raise HTTPException(status_code=404, detail="Approval not found")
    approved = gateway.approvals.approve(approval_id, reviewer.identity_id, str(row["requester_identity_id"]))
    return {"approved": approved}


@app.post("/approvals/{approval_id}/reject")
def reject(approval_id: str, body: ApprovalAction, x_warden_approval_key: str | None = Header(default=None)) -> dict[str, bool]:
    reviewer = _reviewer(x_warden_approval_key)
    return {"rejected": gateway.approvals.reject(approval_id, reviewer.identity_id, body.reason)}


@app.post("/approvals/{approval_id}/revoke")
def revoke(approval_id: str, body: ApprovalAction, x_warden_approval_key: str | None = Header(default=None)) -> dict[str, bool]:
    """Reviewer-only revocation. A consumed operation remains historical, not reversed."""
    reviewer = _reviewer(x_warden_approval_key)
    return {"revoked": gateway.approvals.revoke(approval_id, reviewer.identity_id, body.reason)}


@app.get("/audit")
def audit(x_warden_approval_key: str | None = Header(default=None)) -> list[dict[str, Any]]:
    _reviewer(x_warden_approval_key)
    return gateway.audit.list_events()


@app.get("/policies")
def policies(x_warden_approval_key: str | None = Header(default=None)) -> dict[str, Any]:
    _reviewer(x_warden_approval_key)
    return {"version": gateway.policy.version, "rule_ids": [r.rule_id for r in gateway.policy.rules]}

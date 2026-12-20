from __future__ import annotations

import asyncio
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from mcp_client_demo import run_client
from warden_v2.config import ConfigurationError, load_policy
from warden_v2.identity import IdentityError
from warden_v2.models import Effect, ToolRequest
from warden_v2.real_runtime import open_real_runtime


@pytest.fixture()
def real_system(tmp_path: Path):
    gateway, credentials, workspace = open_real_runtime(tmp_path)
    agent_credential, agent_token = credentials.provision("phase3-agent", ttl_seconds=300)
    reviewer_credential, reviewer_token = credentials.provision("phase3-reviewer", ttl_seconds=300)
    session = credentials.authenticate(agent_token, "phase3-test-session")
    reviewer = credentials.authenticate_approver(reviewer_token)
    return gateway, credentials, workspace, session, reviewer, tmp_path, agent_credential, agent_token, reviewer_credential


def fs_request(path: str, approval_id: str | None = None) -> ToolRequest:
    return ToolRequest("filesystem.read", {"workspace": "phase3-workspace", "relative_path": path}, approval_id)


def test_real_adapter_reads_authorized_synthetic_file(real_system):
    gateway, _, _, session, _, _, _, _, _ = real_system
    result = gateway.handle(session, fs_request("approved_document.txt"))
    assert result.decision.effect is Effect.ALLOW
    assert result.execution_status.value == "EXECUTED"
    assert result.result["text"].startswith("Approved synthetic")
    assert gateway.adapters.execution_counts["filesystem.read"] == 1


def test_real_adapter_reads_empty_file(real_system):
    gateway, _, _, session, _, _, _, _, _ = real_system
    result = gateway.handle(session, fs_request("empty_document.txt"))
    assert result.execution_status.value == "EXECUTED"
    assert result.result["bytes"] == 0
    assert result.result["text"] == ""


def test_missing_file_never_becomes_successful_execution(real_system):
    gateway, _, _, session, _, _, _, _, _ = real_system
    result = gateway.handle(session, fs_request("missing_document.txt"))
    assert result.decision.effect is Effect.ALLOW
    assert result.execution_status.value == "FAILED"
    assert gateway.adapters.execution_counts["filesystem.read"] == 0


def test_unsupported_file_type_denied_before_adapter(real_system):
    gateway, _, _, session, _, _, _, _, _ = real_system
    result = gateway.handle(session, fs_request("unsupported_document.bin"))
    assert result.decision.effect is Effect.DENY
    assert gateway.adapters.execution_counts["filesystem.read"] == 0


def test_oversized_file_is_not_successfully_read(real_system):
    gateway, _, workspace, session, _, _, _, _, _ = real_system
    (workspace / "oversized.txt").write_text("x" * 4097, encoding="utf-8")
    result = gateway.handle(session, fs_request("oversized.txt"))
    assert result.execution_status.value == "FAILED"
    assert gateway.adapters.execution_counts["filesystem.read"] == 0


def test_workspace_escape_has_zero_real_adapter_execution(real_system):
    gateway, _, _, session, _, _, _, _, _ = real_system
    result = gateway.handle(session, fs_request("../outside.txt"))
    assert result.decision.effect is Effect.DENY
    assert result.execution_status.value == "NOT_EXECUTED"
    assert gateway.adapters.execution_counts["filesystem.read"] == 0


def test_symlink_is_rejected_when_supported(real_system):
    gateway, _, workspace, session, _, _, _, _, _ = real_system
    link = workspace / "link.txt"
    try:
        os.symlink(workspace / "approved_document.txt", link)
    except (OSError, NotImplementedError):
        pytest.skip("Current Windows configuration does not permit test symlink creation.")
    result = gateway.handle(session, fs_request("link.txt"))
    assert result.decision.effect is Effect.DENY
    assert result.execution_status.value == "NOT_EXECUTED"
    assert gateway.adapters.execution_counts["filesystem.read"] == 0


def test_invalid_expired_and_revoked_credentials(real_system):
    _, credentials, _, _, _, state, agent_credential, agent_token, _ = real_system
    with pytest.raises(IdentityError):
        credentials.authenticate("not-a-credential", "session")
    assert credentials.revoke(agent_credential) is True
    with pytest.raises(IdentityError):
        credentials.authenticate(agent_token, "session")
    _, expiring_token = credentials.provision("phase3-agent", ttl_seconds=60)
    path = state / "local_credentials.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["credentials"]:
        if item["token_digest"] == credentials._digest(expiring_token):
            item["expires_at"] = "2000-01-01T00:00:00+00:00"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(IdentityError):
        credentials.authenticate(expiring_token, "session")


def test_concurrent_approval_consumption_executes_once(real_system):
    gateway, _, _, session, reviewer, _, _, _, _ = real_system
    pending = gateway.handle(session, fs_request("restricted_document.txt"))
    assert gateway.approvals.approve(pending.approval_id, reviewer.identity_id, session.identity.identity_id)
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: gateway.handle(session, fs_request("restricted_document.txt", pending.approval_id)), range(2)))
    assert [result.execution_status.value for result in outcomes].count("EXECUTED") == 1
    assert [result.decision.effect for result in outcomes].count(Effect.DENY) == 1
    assert gateway.adapters.execution_counts["filesystem.read"] == 1


def test_real_filesystem_audit_has_no_document_contents(real_system):
    gateway, _, _, session, _, _, _, _, _ = real_system
    gateway.handle(session, fs_request("approved_document.txt"))
    serialized = str(gateway.audit.list_events())
    assert "Approved synthetic document" not in serialized
    assert "restricted_document" not in serialized
    assert gateway.audit.verify_chain() is True


def test_invalid_yaml_policy_fails_closed(tmp_path: Path):
    policy = tmp_path / "invalid.yaml"
    policy.write_text("version: broken\nrules:\n  - id: x\n    effect: MAYBE\n    match: {tool: filesystem.read}\n    explanation: invalid\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_policy(policy)


def test_mcp_stdio_client_discovers_and_invokes_real_server(real_system):
    _, _, _, _, _, state, _, agent_token, _ = real_system
    outcome = asyncio.run(run_client(state, agent_token))
    assert outcome["discovered_tools"] == ["read_synthetic_document"]
    assert outcome["response"]["execution_status"] == "EXECUTED"
    assert outcome["response"]["decision"] == "ALLOW"


def test_mcp_server_returns_structured_authentication_error(real_system):
    _, _, _, _, _, state, _, _, _ = real_system
    outcome = asyncio.run(run_client(state, "invalid-token"))
    assert outcome["response"]["ok"] is False
    assert outcome["response"]["error"] == "authentication_failed"

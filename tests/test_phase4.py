from __future__ import annotations

import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from mcp_phase4_client import run_phase4_client
from warden_v2.capabilities import CapabilityError, CapabilityVerifier
from warden_v2.config import ConfigurationError, load_policy
from warden_v2.models import Effect, ToolRequest
from warden_v2.phase4_runtime import open_phase4_runtime
from warden_v2.resource_service import ResourceServiceError


@pytest.fixture()
def phase4(tmp_path: Path):
    gateway, credentials, service = open_phase4_runtime(tmp_path)
    _agent_id, agent_token = credentials.provision("phase4-agent", 300)
    _reviewer_id, reviewer_token = credentials.provision("phase4-reviewer", 300)
    return gateway, credentials.authenticate(agent_token, "phase4-session"), credentials.authenticate_approver(reviewer_token), service, tmp_path


def request(name: str, approval_id: str | None = None) -> ToolRequest:
    return ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": name}, approval_id)


def capability(gateway, **overrides):
    values = {"subject": "phase4-agent", "resource": "protected-workspace/approved.txt", "operation": "read",
              "policy_version": gateway.policy.version, "audience": "your-warden-protected-filesystem", "ttl_seconds": 60}
    values.update(overrides)
    return gateway.capability_authority.issue(**values)


def test_valid_gateway_authorization_reaches_separate_resource_service(phase4):
    gateway, session, _, service, _ = phase4
    result = gateway.handle(session, request("approved.txt"))
    assert result.decision.effect is Effect.ALLOW
    assert result.execution_status.value == "EXECUTED"
    assert service.adapter.execution_counts["filesystem.read"] == 1
    assert session.identity.workspaces["protected-workspace"] == "resource-service-owned"


def test_missing_capability_is_rejected_by_resource_service(phase4):
    _, _, _, service, _ = phase4
    with pytest.raises(CapabilityError):
        service.read("")
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_expired_capability_is_rejected(phase4):
    gateway, _, _, service, _ = phase4
    token, _ = capability(gateway, ttl_seconds=1)
    time.sleep(1.1)
    with pytest.raises(CapabilityError):
        service.read(token)
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_revoked_capability_is_rejected(phase4):
    gateway, _, _, service, _ = phase4
    token, jti = capability(gateway)
    service.verifier.revoke(jti)
    with pytest.raises(CapabilityError):
        service.read(token)
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_wrong_resource_operation_and_subject_are_rejected(phase4):
    gateway, _, _, service, _ = phase4
    wrong_resource, _ = capability(gateway, resource="other-workspace/approved.txt")
    with pytest.raises(CapabilityError): service.read(wrong_resource)
    wrong_operation, _ = capability(gateway, operation="write")
    with pytest.raises(CapabilityError): service.read(wrong_operation)
    wrong_subject, _ = capability(gateway, subject="other-agent")
    with pytest.raises(CapabilityError): service.read(wrong_subject)
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_policy_version_change_invalidates_capability(phase4):
    gateway, _, _, service, _ = phase4
    token, _ = capability(gateway)
    service.policy_version = "phase4-capability-v2"
    with pytest.raises(CapabilityError): service.read(token)
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_single_use_capability_cannot_be_replayed(phase4):
    gateway, _, _, service, _ = phase4
    token, _ = capability(gateway)
    assert service.read(token)["text"].startswith("Synthetic protected")
    with pytest.raises(CapabilityError): service.read(token)
    assert service.adapter.execution_counts["filesystem.read"] == 1


def test_restricted_request_requires_human_approval_then_executes_once(phase4):
    gateway, session, reviewer, service, _ = phase4
    pending = gateway.handle(session, request("restricted.txt"))
    assert pending.decision.effect is Effect.REQUIRE_APPROVAL
    assert service.adapter.execution_counts["filesystem.read"] == 0
    assert gateway.approvals.approve(pending.approval_id, reviewer.identity_id, session.identity.identity_id)
    result = gateway.handle(session, request("restricted.txt", pending.approval_id))
    assert result.execution_status.value == "EXECUTED"
    assert service.adapter.execution_counts["filesystem.read"] == 1


def test_concurrent_approval_consumption_only_one_resource_read(phase4):
    gateway, session, reviewer, service, _ = phase4
    pending = gateway.handle(session, request("restricted.txt"))
    assert gateway.approvals.approve(pending.approval_id, reviewer.identity_id, session.identity.identity_id)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: gateway.handle(session, request("restricted.txt", pending.approval_id)), range(2)))
    assert [r.execution_status.value for r in results].count("EXECUTED") == 1
    assert service.adapter.execution_counts["filesystem.read"] == 1


def test_resource_service_availability_failure_has_no_read(phase4):
    gateway, session, _, service, _ = phase4
    service.available = False
    result = gateway.handle(session, request("approved.txt"))
    assert result.execution_status.value == "FAILED"
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_database_availability_failure_prevents_resource_access(phase4, monkeypatch):
    gateway, _, _, service, _ = phase4
    token, _ = capability(gateway)
    def broken(*_args, **_kwargs): raise sqlite3.OperationalError("synthetic database unavailable")
    monkeypatch.setattr(service.verifier, "verify_and_consume", broken)
    with pytest.raises(sqlite3.OperationalError): service.read(token)
    assert service.adapter.execution_counts["filesystem.read"] == 0


def test_missing_policy_configuration_fails_closed(tmp_path: Path):
    with pytest.raises(ConfigurationError): load_policy(tmp_path / "missing.yaml")


def test_audit_has_complete_metadata_without_document_contents(phase4):
    gateway, session, _, _, _ = phase4
    result = gateway.handle(session, request("approved.txt"))
    event = next(item for item in gateway.audit.list_events() if item["event_id"] == result.audit_event_id)
    for key in ("event_id", "timestamp", "session_id", "identity_id", "tool_name", "decision", "rule_id", "explanation", "execution_status", "request_digest"):
        assert event[key] not in (None, "")
    assert "Synthetic protected document" not in str(event)
    assert gateway.audit.verify_chain()


def test_phase4_mcp_client_discovers_only_mediated_tool(phase4):
    _, _, _, _, state = phase4
    # Provision a fresh credential because the fixture does not expose its token.
    gateway, credentials, _service = open_phase4_runtime(state)
    _credential_id, token = credentials.provision("phase4-agent", 300)
    import asyncio
    outcome = asyncio.run(run_phase4_client(state, token))
    assert outcome["tools"] == ["read_protected_document"]
    assert outcome["response"]["decision"] == "ALLOW"
    assert outcome["response"]["execution_status"] == "EXECUTED"

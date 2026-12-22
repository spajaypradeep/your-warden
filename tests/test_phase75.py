"""Phase 7.5 reliability, audit-projection, CLI/API boundary regression tests."""

from __future__ import annotations

import sqlite3
import zipfile
from pathlib import Path

import yaml

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from warden_v2.api import create_app
from warden_v2.approvals import ApprovalStore
from warden_v2.audit import AuditStoreError
from warden_v2.cli import app
from warden_v2.models import ExecutionStatus, ToolRequest
from warden_v2.runtime import build_runtime


def _runtime(tmp_path: Path):
    gateway, identities = build_runtime(tmp_path)
    session = identities.authenticate("student-agent-key", "phase75-agent")
    reviewer = identities.authenticate_approver("local-reviewer-key")
    return gateway, session, reviewer


def _commit(approval_id: str | None = None) -> ToolRequest:
    return ToolRequest("git.commit", {"workspace": "student-workspace", "relative_path": ".", "message": "synthetic commit"}, approval_id)


def test_approval_lifecycle_outbox_projects_all_supported_transitions_once(tmp_path: Path) -> None:
    gateway, session, reviewer = _runtime(tmp_path)
    pending = gateway.handle(session, _commit())
    assert pending.approval_id
    approved, projection = gateway.approve_approval(pending.approval_id, reviewer.identity_id, "review-1")
    assert approved and projection.ok
    consumed = gateway.handle(session, _commit(pending.approval_id))
    assert consumed.execution_status is ExecutionStatus.EXECUTED

    rejected_id = gateway.approvals.create("agent-student", "git.commit", "reject", gateway.policy.version, correlation_id="reject-1")
    assert gateway.reject_approval(rejected_id, reviewer.identity_id, "Not in scope", "reject-1")[0]
    revoked_id = gateway.approvals.create("agent-student", "git.commit", "revoke", gateway.policy.version, correlation_id="revoke-1")
    assert gateway.approve_approval(revoked_id, reviewer.identity_id, "revoke-1")[0]
    assert gateway.revoke_approval(revoked_id, reviewer.identity_id, "Scope changed", "revoke-1")[0]
    expired_id = gateway.approvals.create("agent-student", "git.commit", "expired", gateway.policy.version, ttl_seconds=1, correlation_id="expired-1")
    with sqlite3.connect(gateway.approvals.path) as conn:
        conn.execute("UPDATE approvals SET expires_at='2000-01-01T00:00:00+00:00' WHERE approval_id=?", (expired_id,))
    gateway.list_approvals()

    lifecycle = {event["decision"] for event in gateway.audit.list_events(limit=500) if event["rule_id"] == "approval-lifecycle"}
    assert {"APPROVAL_REQUESTED", "APPROVAL_GRANTED", "APPROVAL_CONSUMED", "APPROVAL_REJECTED", "APPROVAL_REVOKED", "APPROVAL_EXPIRED"} <= lifecycle
    count_before = gateway.audit.count_events()
    assert gateway.reconcile_approval_audit().pending == 0
    assert gateway.reconcile_approval_audit().pending == 0
    assert gateway.audit.count_events() == count_before
    assert gateway.audit.verify_chain()
    all_events = str(gateway.audit.list_events(limit=500))
    assert "synthetic commit" not in all_events


def test_audit_projection_failure_consumes_approval_but_fails_closed_before_adapter(tmp_path: Path, monkeypatch) -> None:
    gateway, session, reviewer = _runtime(tmp_path)
    approval_id = gateway.approvals.create("agent-student", "git.commit", "digest", gateway.policy.version)
    # Bind this approval to the actual canonical request digest before approving.
    requested = gateway.handle(session, _commit())
    assert requested.approval_id
    assert gateway.approve_approval(requested.approval_id, reviewer.identity_id, "review")[0]
    before = gateway.adapters.execution_counts["git.commit"]

    def unavailable(**_kwargs):
        raise AuditStoreError("synthetic audit outage")

    monkeypatch.setattr(gateway.audit, "record", unavailable)
    result = gateway.handle(session, _commit(requested.approval_id))
    assert result.execution_status is ExecutionStatus.NOT_EXECUTED
    assert gateway.adapters.execution_counts["git.commit"] == before
    assert gateway.approvals.get(requested.approval_id)["status"] == "CONSUMED"
    assert gateway.approvals.pending_audit_events()


def test_approval_schema_migrates_legacy_event_columns(tmp_path: Path) -> None:
    database = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(database) as conn:
        conn.execute("CREATE TABLE approval_schema (version INTEGER NOT NULL)")
        conn.execute("INSERT INTO approval_schema VALUES (2)")
        conn.execute("CREATE TABLE approvals (approval_id TEXT PRIMARY KEY, requester_identity_id TEXT NOT NULL, tool_name TEXT NOT NULL, request_digest TEXT NOT NULL, policy_version TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL, approver_identity_id TEXT, consumed_at TEXT, rejection_reason TEXT, revoked_at TEXT, revoked_by_identity_id TEXT, revocation_reason TEXT)")
        conn.execute("CREATE TABLE approval_events (event_id TEXT PRIMARY KEY, approval_id TEXT NOT NULL, timestamp TEXT NOT NULL, actor_identity_id TEXT NOT NULL, event_type TEXT NOT NULL, reason TEXT)")
        conn.execute("INSERT INTO approvals VALUES ('apr_old','agent','git.commit','digest','v1','2026-01-01T00:00:00+00:00','2099-01-01T00:00:00+00:00','PENDING',NULL,NULL,NULL,NULL,NULL,NULL)")
        conn.execute("INSERT INTO approval_events VALUES ('ape_old','apr_old','2026-01-01T00:00:00+00:00','agent','CREATED',NULL)")
    store = ApprovalStore(database)
    event = store.events("apr_old")[0]
    assert store.schema_version() == 3
    assert event["lifecycle_event"] == "APPROVAL_REQUESTED"
    assert event["event_order"] == 1


def test_versioned_api_authentication_pagination_and_real_persisted_data(tmp_path: Path) -> None:
    client = TestClient(create_app(tmp_path / "api"))
    _reviewer_id, reviewer_token = client.app.state.warden.auth.setup(3600)
    _viewer_id, viewer_token = client.app.state.warden.auth.issue("viewer", reviewer_token, 3600)
    viewer = {"X-Warden-Client-Key": viewer_token}
    reviewer = {"X-Warden-Approval-Key": reviewer_token}

    assert client.get("/api/v1/local-session").json() == {"authenticated": False}
    assert client.get("/api/v1/overview").status_code == 401
    assert client.get("/api/v1/policies", headers=viewer).status_code == 401
    session = client.post("/api/v1/local-session", headers=reviewer, json={"role": "reviewer"})
    assert session.status_code == 200
    assert client.get("/api/v1/local-session").json()["role"] == "reviewer"
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/overview", headers=viewer).status_code == 200
    assert client.get("/api/v1/policies", headers=reviewer).status_code == 200
    assert client.get("/api/v1/profiles", headers=viewer).json()
    integration_id = client.get("/api/v1/integrations", headers=viewer).json()[0]["provider"]
    assert client.get(f"/api/v1/integrations/{integration_id}", headers=viewer).status_code == 200
    assert client.get("/api/v1/audit?limit=1&offset=0", headers=reviewer).json()["limit"] == 1
    invalid = client.post("/api/v1/assessments", headers=reviewer, json={"provider": "codex", "configuration_content": "", "path": "C:/personal"})
    assert invalid.status_code == 422 and "personal" not in invalid.text
    assessment = client.post("/api/v1/assessments", headers=reviewer, json={"provider": "codex", "configuration_content": "approval_policy = 'on-request'\nsandbox_mode = 'workspace-write'\n"})
    assert assessment.status_code == 200 and assessment.json()["runtime_guarantees"] == "RUNTIME_UNVERIFIED"
    assert client.get("/api/v1/assessments", headers=viewer).json()["total"] == 1
    verification = client.post("/api/v1/verifications", headers=reviewer, json={"profile": "individual-developer", "report_format": "html"})
    assert verification.status_code == 200
    verification_id = verification.json()["evidence_id"]
    # The evidence id is a report-independent stable identifier returned by the
    # API. Locate its actual persisted verification record rather than inventing
    # an in-memory dashboard object.
    listed = client.get("/api/v1/verifications", headers=viewer).json()
    assert listed["total"] == 1
    stored_id = listed["items"][0]["id"]
    assert stored_id == verification_id
    assert client.get(f"/api/v1/verifications/{verification_id}", headers=viewer).status_code == 200
    assert client.get(f"/api/v1/verifications/{stored_id}/results", headers=viewer).status_code == 200
    reports = client.get("/api/v1/reports", headers=viewer).json()
    assert reports["total"] == 1
    assert client.get(f"/api/v1/reports/{reports['items'][0]['id']}/download", headers=viewer).status_code == 200
    assert verification_id
    schema = client.get("/api/v1/openapi.json").json()
    assert "/api/v1/local-session" in schema["paths"]
    assert "/api/v1/approvals/{approval_id}/revoke" in schema["paths"]


def test_cli_init_and_synthetic_service_lifecycle(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["init", "--directory", str(tmp_path), "--non-interactive", "--profile", "software-agency"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / ".your-warden" / "onboarding.json").is_file()
    start = runner.invoke(app, ["service", "start", "--directory", str(tmp_path)])
    try:
        assert start.exit_code == 0, start.output
        assert '"running": true' in start.output
        assert runner.invoke(app, ["service", "status", "--directory", str(tmp_path)]).exit_code == 0
    finally:
        stopped = runner.invoke(app, ["service", "stop", "--directory", str(tmp_path)])
        assert stopped.exit_code == 0, stopped.output


def test_cli_isolation_verification_reports_denial_without_extra_execution(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["isolation", "verify", "--output", str(tmp_path / "isolation.json")])
    assert result.exit_code == 0, result.output
    assert '"denial_zero_additional_execution": true' in result.output
    assert (tmp_path / "isolation.json").is_file()


def test_local_wheel_builder_includes_runtime_policy_and_demo_data(tmp_path: Path) -> None:
    import warden_build

    wheel_name = warden_build.build_wheel(tmp_path)
    with zipfile.ZipFile(tmp_path / wheel_name) as wheel:
        names = set(wheel.namelist())
    assert "warden_v2/data/profiles/software-agency.yaml" in names
    assert "warden_v2/data/policies/phase4_protected_resource.yaml" in names
    assert "warden_v2/data/examples/providers/codex-config.toml" in names


def test_compose_demo_has_synthetic_mount_and_no_host_privilege_escape() -> None:
    root = Path(__file__).resolve().parent.parent
    compose = yaml.safe_load((root / "compose.yaml").read_text(encoding="utf-8"))
    services = compose["services"]
    assert {"warden-init", "warden-gateway", "warden-resource", "warden-demo-client"} <= set(services)
    assert services["warden-resource"]["volumes"][0].endswith(":/srv/your-warden/protected:ro")
    assert "volumes" not in services["warden-gateway"] or all("protected" not in str(volume) for volume in services["warden-gateway"]["volumes"])
    serialized = (root / "compose.yaml").read_text(encoding="utf-8").lower()
    assert "privileged:" not in serialized and "network_mode: host" not in serialized and "/var/run/docker.sock" not in serialized

"""Phase 8.1 local-auth integration tests; no plaintext secret is persisted."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from warden_v2.api import create_app
from warden_v2.cli import app


def test_fresh_setup_issue_login_revoke_and_logout(tmp_path: Path) -> None:
    client = TestClient(create_app(tmp_path / "local"))
    assert client.get("/api/v1/auth/status").json()["configured"] is False
    assert client.post("/api/v1/local-session", json={"role": "viewer"}).status_code == 409

    auth = client.app.state.warden.auth
    reviewer_id, reviewer_token = auth.setup(3600)
    viewer_id, viewer_token = auth.issue("viewer", reviewer_token, 3600)
    assert reviewer_id != viewer_id
    assert viewer_token not in (client.app.state.warden.state_dir / "dashboard_credentials.json").read_text(encoding="utf-8")

    viewer_headers = {"X-Warden-Client-Key": viewer_token}
    assert client.post("/api/v1/local-session", headers=viewer_headers, json={"role": "viewer"}).status_code == 200
    assert client.get("/api/v1/local-session").json()["role"] == "viewer"
    assert client.get("/api/v1/overview").status_code == 200
    assert client.get("/api/v1/policies").status_code == 401
    assert client.post("/api/v1/local-session/logout").status_code == 200
    assert client.get("/api/v1/local-session").json() == {"authenticated": False}

    assert auth.revoke(viewer_id, reviewer_token)
    assert client.post("/api/v1/local-session", headers=viewer_headers, json={"role": "viewer"}).status_code == 401
    reviewer_headers = {"X-Warden-Approval-Key": reviewer_token}
    assert client.post("/api/v1/local-session", headers=reviewer_headers, json={"role": "reviewer"}).status_code == 200
    assert client.get("/api/v1/policies").status_code == 200


def test_bootstrap_is_single_use_and_cli_issue_uses_same_store(tmp_path: Path) -> None:
    runner = CliRunner()
    setup = runner.invoke(app, ["auth", "setup", "--directory", str(tmp_path), "--yes"])
    assert setup.exit_code == 0, setup.output
    token = setup.output.strip().splitlines()[-1]
    assert runner.invoke(app, ["auth", "setup", "--directory", str(tmp_path), "--yes"]).exit_code == 2
    issued = runner.invoke(app, ["auth", "issue", "--directory", str(tmp_path), "--role", "viewer"], input=f"{token}\n")
    assert issued.exit_code == 0, issued.output
    viewer_token = issued.output.strip().splitlines()[-1]
    client = TestClient(create_app(tmp_path / ".your-warden" / "dashboard-state"))
    assert client.post("/api/v1/local-session", headers={"X-Warden-Client-Key": viewer_token}, json={"role": "viewer"}).status_code == 200


def test_demo_mode_is_separate_and_never_available_normally(tmp_path: Path, monkeypatch) -> None:
    normal = TestClient(create_app(tmp_path / "normal"))
    assert normal.post("/api/v1/demo-session").status_code == 404
    monkeypatch.setenv("WARDEN_V2_DEMO_MODE", "1")
    demo = TestClient(create_app(tmp_path / "demo"))
    assert demo.get("/api/v1/auth/status").json()["demo_mode"] is True
    assert demo.post("/api/v1/demo-session").status_code == 200
    assert demo.get("/api/v1/overview").json()["verification_runs"] == 1
    assert demo.get("/api/v1/approvals").status_code == 401

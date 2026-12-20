from __future__ import annotations

import threading
from pathlib import Path

from typer.testing import CliRunner

from warden_v2.approvals import ApprovalStore
from warden_v2.cli import app
from warden_v2.providers import ProviderAssessmentError, assess
from warden_v2.requirements import load_builtin_profile
from warden_v2.verification import ResultState, run_verification


def test_approval_revocation_is_atomic_audited_and_does_not_reverse_consumed(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path / "approvals.sqlite3")
    approval = store.create("requester", "git.commit", "digest", "v1")
    # Phase 7.5 advances the durable approval schema with an audit outbox.
    assert store.schema_version() == 3
    assert store.approve(approval, "reviewer", "requester")
    assert store.revoke(approval, "reviewer", "scope changed")
    assert not store.revoke(approval, "reviewer", "again")
    assert not store.consume(approval, "requester", "git.commit", "digest", "v1")
    assert store.list()[0]["status"] == "REVOKED"
    events = store.events(approval)
    assert any(event["event_type"] == "REVOKED" for event in events)
    assert any(event["lifecycle_event"] == "APPROVAL_REVOKED" for event in events)
    completed = store.create("requester", "git.commit", "digest2", "v1")
    assert store.approve(completed, "reviewer", "requester")
    assert store.consume(completed, "requester", "git.commit", "digest2", "v1")
    assert not store.revoke(completed, "reviewer", "too late")


def test_concurrent_revoke_and_consume_produces_one_terminal_transition(tmp_path: Path) -> None:
    store = ApprovalStore(tmp_path / "approvals.sqlite3")
    approval = store.create("requester", "git.commit", "digest", "v1")
    store.approve(approval, "reviewer", "requester")
    barrier, outcomes = threading.Barrier(2), []
    def revoke(): barrier.wait(); outcomes.append(store.revoke(approval, "reviewer", "scope changed"))
    def consume(): barrier.wait(); outcomes.append(store.consume(approval, "requester", "git.commit", "digest", "v1"))
    first, second = threading.Thread(target=revoke), threading.Thread(target=consume)
    first.start(); second.start(); first.join(); second.join()
    assert outcomes.count(True) == 1
    assert store.list()[0]["status"] in {"REVOKED", "CONSUMED"}


def test_provider_assessments_use_explicit_synthetic_files_and_redact_values() -> None:
    root = Path(__file__).resolve().parent.parent / "examples" / "providers"
    claude, codex, gemini = (assess("claude-code", root / "claude-code-settings.json"), assess("codex", root / "codex-config.toml"), assess("gemini-cli", root / "gemini-settings.json"))
    assert claude.permission_categories["deny"].startswith("DECLARED")
    assert codex.declared_sandbox_preferences["sandbox_mode"] == "workspace-write"
    assert gemini.declared_mcp_servers == ("synthetic",)
    assert "never-export" not in str(codex.as_dict()) and "never-export" not in str(gemini.as_dict())


def test_provider_rejects_wrong_extension_and_verification_now_checks_revocation(tmp_path: Path) -> None:
    invalid = tmp_path / "settings.txt"; invalid.write_text("{}", encoding="utf-8")
    try: assess("claude-code", invalid)
    except ProviderAssessmentError: pass
    else: raise AssertionError("wrong configuration extension accepted")
    result = {item.check_id: item for item in run_verification(load_builtin_profile("confidential-client")).results}
    assert result["approval_revocation"].result == ResultState.PASS


def test_cli_doctor_help_and_assess(tmp_path: Path) -> None:
    runner = CliRunner(); root = Path(__file__).resolve().parent.parent / "examples" / "providers"
    assert runner.invoke(app, ["--help"]).exit_code == 0
    assert runner.invoke(app, ["doctor"]).exit_code == 0
    output = tmp_path / "assessment.json"
    result = runner.invoke(app, ["assess", "--provider", "codex", "--config", str(root / "codex-config.toml"), "--output", str(output)])
    assert result.exit_code == 0, result.output
    assert output.is_file() and "RUNTIME_UNVERIFIED" in output.read_text(encoding="utf-8")

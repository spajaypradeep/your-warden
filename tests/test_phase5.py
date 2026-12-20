"""Regression tests for the local continuous verification and reporting layer."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from typer.testing import CliRunner

from warden_v2.cli import app
from warden_v2.integrations import integration_registry
from warden_v2.reporting import compare_runs, html_report, read_json, write_html, write_json, write_markdown
from warden_v2.requirements import RequirementProfileError, load_builtin_profile, load_profile
from warden_v2.verification import ResultState, calculate_metrics, run_verification


def test_profiles_validate_and_reject_unknown_requirement_shape(tmp_path: Path) -> None:
    invalid = tmp_path / "bad.yaml"
    invalid.write_text("profile: {name: bad, version: '1', description: bad}\nrequirements: [{id: missing}]\n", encoding="utf-8")
    try:
        load_profile(invalid)
    except RequirementProfileError:
        pass
    else:
        raise AssertionError("Invalid requirement profile was accepted.")


def test_verification_reports_unverified_without_turning_it_into_pass() -> None:
    run = run_verification(load_builtin_profile("confidential-client"))
    lookup = {item.check_id: item for item in run.results}
    assert lookup["graceful_shutdown"].result == ResultState.UNVERIFIED
    assert lookup["approval_request_integrity"].result == ResultState.PASS
    assert lookup["approval_revocation"].result == ResultState.PASS
    assert {item.check_id for item in run.results if item.result == ResultState.UNVERIFIED} == {"graceful_shutdown"}


def test_reports_are_sanitized_escaped_and_comparable(tmp_path: Path) -> None:
    run = run_verification(load_builtin_profile("individual-developer"))
    json_path = write_json(run, tmp_path / "evidence.json")
    markdown_path = write_markdown(run, tmp_path / "evidence.md")
    html_path = write_html(run, tmp_path / "evidence.html")
    assert read_json(json_path)["metrics"]["passed"] > 0
    assert "Raw synthetic document content" in markdown_path.read_text(encoding="utf-8")
    assert "Local/offline report" in html_path.read_text(encoding="utf-8")
    altered = run.as_dict(); altered["results"][0]["result"] = "FAIL"
    delta = compare_runs(run.as_dict(), altered)
    assert delta["changes"][0]["current"] == "FAIL"
    hostile = replace(run, results=(replace(run.results[0], actual_behavior="<script>alert('x')</script>"), *run.results[1:]))
    rendered = html_report(hostile)
    assert "&lt;script&gt;alert(&#x27;x&#x27;)&lt;/script&gt;" in rendered


def test_metrics_avoid_division_by_zero() -> None:
    assert calculate_metrics([])["verification_coverage_percent"] == 0.0
    assert calculate_metrics([])["pass_rate_conclusive_percent"] == 0.0


def test_cli_verify_json_and_helpful_configuration_failure(tmp_path: Path) -> None:
    runner = CliRunner()
    output = tmp_path / "result.json"
    result = runner.invoke(app, ["verify", "--profile", "software-agency", "--format", "json", "--output", str(output)])
    assert result.exit_code == 0, result.output
    assert output.is_file()
    bad = runner.invoke(app, ["verify", "--profile", "not-a-profile"])
    assert bad.exit_code == 2
    assert "Unknown profile" in bad.output


def test_cli_demo_creates_offline_reports_and_intentional_states(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["demo", "--output-dir", str(tmp_path)])
    assert result.exit_code == 1  # intentionally visible synthetic failure is appropriate for CI.
    assert (tmp_path / "northstar-report.html").is_file()
    body = (tmp_path / "northstar-report.md").read_text(encoding="utf-8")
    assert "demo_intentional_fail" in body and "UNVERIFIED" in body and "WARNING" in body


def test_integration_registry_does_not_overclaim_third_party_runtime_support() -> None:
    records = {record.provider: record for record in integration_registry()}
    assert records["Your Warden native"].status == "IMPLEMENTED"
    assert records["OpenAI Codex"].runtime_verification == "UNSUPPORTED"

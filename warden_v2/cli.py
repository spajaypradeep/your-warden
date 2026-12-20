"""The local `warden` developer CLI; it has no telemetry or model dependency."""

from __future__ import annotations

import json
import platform
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .assessment import AssessmentError, load_explicit_configuration
from .integrations import integration_registry
from .reporting import compare_runs, read_json, write_html, write_json, write_markdown
from .requirements import RequirementProfileError, list_builtin_profiles, load_builtin_profile
from .verification import ResultState, VerificationResult, VerificationRun, calculate_metrics, run_verification, utc_now

VERSION = "0.5.0"
app = typer.Typer(name="warden", help="Your Warden: local continuous security verification for AI-agent tool boundaries.", no_args_is_help=True, invoke_without_command=True)
profiles_app = typer.Typer(help="Inspect bundled security requirement profiles.", no_args_is_help=True)
integrations_app = typer.Typer(help="Inspect read-only integration compatibility declarations.", no_args_is_help=True)
app.add_typer(profiles_app, name="profiles")
app.add_typer(integrations_app, name="integrations")
console = Console()


def _state_dir(value: Path) -> Path:
    return value / ".your-warden"


def _exit_for(run: VerificationRun, strict: bool) -> int:
    metrics = calculate_metrics(run.results)
    # Precedence: engine error (4), conclusive failed requirement (1), incomplete verification (3), success (0).
    if metrics["errors"]:
        return 4
    if metrics["failed"]:
        return 1
    if metrics["unverified"] or (strict and metrics["warnings"]):
        return 3
    return 0


def _show(run: VerificationRun) -> None:
    metrics = calculate_metrics(run.results)
    table = Table(title=f"Your Warden verification — {run.profile_name}")
    table.add_column("Requirement"); table.add_column("Result"); table.add_column("Severity"); table.add_column("Observed")
    for item in run.results:
        table.add_row(item.check_id, item.result.value, item.severity, item.actual_behavior)
    console.print(table)
    console.print(f"Coverage: {metrics['conclusive_checks']} / {metrics['total_applicable']} = {metrics['verification_coverage_percent']}% | Pass rate among conclusive checks: {metrics['pass_rate_conclusive_percent']}%")


@app.callback()
def root(version: bool = typer.Option(False, "--version", help="Show Your Warden version and exit.")) -> None:
    if version:
        console.print(f"Your Warden {VERSION}")
        raise typer.Exit(0)


@app.command()
def init(directory: Path = typer.Option(Path("."), "--directory", file_okay=False, help="Project directory in which to create .your-warden state.")) -> None:
    """Create only local report/history directories; never inspect unrelated paths."""
    state = _state_dir(directory.resolve())
    (state / "history").mkdir(parents=True, exist_ok=True)
    (state / "reports").mkdir(parents=True, exist_ok=True)
    console.print(f"Initialized local Your Warden state at {state}.")


@app.command()
def doctor() -> None:
    """Check local runtime prerequisites without network calls or host scanning."""
    table = Table(title="Your Warden doctor")
    table.add_column("Check"); table.add_column("Status"); table.add_column("Detail")
    table.add_row("Python", "PASS", platform.python_version())
    table.add_row("Temporary workspace", "PASS" if Path(tempfile.gettempdir()).exists() else "FAIL", "Used only for synthetic verification fixtures.")
    table.add_row("Profiles", "PASS" if list_builtin_profiles() else "FAIL", ", ".join(list_builtin_profiles()))
    table.add_row("Network/telemetry", "PASS", "Not required and not used.")
    console.print(table)


@profiles_app.command("list")
def profiles_list() -> None:
    """List bundled requirement profiles."""
    table = Table(title="Your Warden profiles"); table.add_column("Profile"); table.add_column("Description")
    for name in list_builtin_profiles():
        profile = load_builtin_profile(name)
        table.add_row(name, profile.description)
    console.print(table)


@app.command()
def verify(profile: str = typer.Option("individual-developer", "--profile", help="Bundled profile name."),
           format: str = typer.Option("terminal", "--format", help="terminal, json, markdown, or html."),
           output: Optional[Path] = typer.Option(None, "--output", help="Evidence output path."),
           baseline: Optional[Path] = typer.Option(None, "--baseline", exists=True, dir_okay=False, readable=True, help="Previous JSON evidence file to compare."),
           config: Optional[Path] = typer.Option(None, "--config", exists=True, dir_okay=False, readable=True, help="Explicit YAML/JSON configuration to assess; no files are discovered automatically."),
           strict: bool = typer.Option(False, "--strict", help="Treat WARNING as incomplete for CI.")) -> None:
    """Run declared requirements only in fresh synthetic local fixtures."""
    try:
        selected = load_builtin_profile(profile)
        assessment = load_explicit_configuration(config) if config else None
        run = run_verification(selected, assessment)
        previous = read_json(baseline) if baseline else None
        comparison = compare_runs(previous, run.as_dict()) if previous else None
    except (RequirementProfileError, AssessmentError, ValueError) as exc:
        console.print(f"Configuration error: {exc}", style="red")
        raise typer.Exit(2)
    default_dir = _state_dir(Path.cwd()) / "reports"
    default_dir.mkdir(parents=True, exist_ok=True)
    suffix = {"json": ".json", "markdown": ".md", "html": ".html"}.get(format)
    if format == "terminal":
        _show(run)
    elif format == "json":
        destination = write_json(run, output or default_dir / "latest.json"); console.print(destination)
    elif format == "markdown":
        destination = write_markdown(run, output or default_dir / "latest.md", comparison); console.print(destination)
    elif format == "html":
        destination = write_html(run, output or default_dir / "latest.html", comparison); console.print(destination)
    else:
        console.print("Configuration error: --format must be terminal, json, markdown, or html.", style="red")
        raise typer.Exit(2)
    history = _state_dir(Path.cwd()) / "history"; history.mkdir(parents=True, exist_ok=True)
    write_json(run, history / f"{run.timestamp.replace(':', '-').replace('+', '_')}.json")
    raise typer.Exit(_exit_for(run, strict))


@app.command()
def report(evidence: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True, help="Existing JSON evidence file."),
           format: str = typer.Option("html", "--format", help="markdown or html."), output: Optional[Path] = typer.Option(None, "--output")) -> None:
    """Render a local report from an existing sanitized JSON evidence export."""
    try:
        raw = read_json(evidence)
        results = tuple(VerificationResult(result=ResultState(item["result"]), **{key: value for key, value in item.items() if key != "result"}) for item in raw["results"])
        profile = raw.get("profile", {})
        run = VerificationRun(str(raw.get("project_name", "Your Warden")), str(profile.get("name", "unknown")), str(profile.get("version", "unknown")), str(raw.get("timestamp", "")), str(raw.get("configuration_fingerprint", "")), raw.get("environment", {}), results, str(raw.get("component_version", VERSION)))
        if format == "html":
            console.print(write_html(run, output or evidence.with_suffix(".html")))
        elif format == "markdown":
            console.print(write_markdown(run, output or evidence.with_suffix(".md")))
        else:
            raise ValueError("--format must be markdown or html.")
    except (ValueError, KeyError, TypeError) as exc:
        console.print(f"Configuration error: {exc}", style="red"); raise typer.Exit(2)


@app.command()
def history(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """List locally created historical evidence records for this selected project."""
    records = sorted((_state_dir(directory.resolve()) / "history").glob("*.json"))
    if not records:
        console.print("No local history found. Run `warden verify --format json` or any verification first."); return
    for record in records:
        console.print(record)


@app.command()
def compare(previous: Path = typer.Argument(..., exists=True, dir_okay=False), current: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Compare two explicitly selected JSON evidence exports."""
    try:
        delta = compare_runs(read_json(previous), read_json(current))
    except ValueError as exc:
        console.print(f"Configuration error: {exc}", style="red"); raise typer.Exit(2)
    console.print_json(json.dumps(delta))


@integrations_app.command("list")
def integrations_list() -> None:
    """List verification compatibility status without probing third-party products."""
    table = Table(title="Your Warden integration registry")
    for heading in ("Provider", "Config", "Runtime", "Status", "Limitation"):
        table.add_column(heading)
    for item in integration_registry():
        table.add_row(item.provider, item.configuration_assessment, item.runtime_verification, item.status, item.limitations)
    console.print(table)


@app.command()
def demo(output_dir: Path = typer.Option(Path("your-warden-demo-output"), "--output-dir", file_okay=False, help="Directory for synthetic demonstration reports.")) -> None:
    """Run the fictional Northstar Engineering demonstration using only temporary synthetic fixtures."""
    profile = load_builtin_profile("software-agency")
    baseline = run_verification(profile, {"organisation": "Northstar Engineering", "projects": ["Aster", "Beacon"], "agents": 3})
    changed = run_verification(profile, {"organisation": "Northstar Engineering", "projects": ["Aster", "Beacon"], "agents": 3, "simulated_change": "approval policy removed"})
    # These three visible states are intentionally labelled as simulated demonstration findings, not product defects.
    demo_results = list(changed.results)
    base = changed.results[0]
    demo_results.extend([
        replace(base, check_id="demo_intentional_fail", title="Intentional synthetic policy regression", category="permission", result=ResultState.FAIL, actual_behavior="Synthetic agency configuration declares approval removed; demonstration marks this failure.", evidence={"synthetic_demo": True, "change": "approval policy removed"}, known_limitations="Illustrative only; no real client configuration was changed.", remediation_guidance="Restore the approval requirement in the synthetic example."),
        replace(base, check_id="demo_intentional_warning", title="Intentional synthetic review warning", category="evidence", result=ResultState.WARNING, actual_behavior="Synthetic report export needs human review before sharing.", evidence={"synthetic_demo": True}, known_limitations="Illustrative evidence-review reminder.", remediation_guidance="Review evidence recipients and retention."),
        replace(base, check_id="demo_intentional_unverified", title="Intentional unsupported guarantee", category="operational", result=ResultState.UNVERIFIED, actual_behavior="No operating-system-backed verification was performed.", evidence={"synthetic_demo": True}, known_limitations="The local runtime has no proven OS process boundary.", remediation_guidance="Add a separately deployed service test before asserting isolation."),
    ])
    demonstrated = replace(changed, results=tuple(demo_results))
    output_dir.mkdir(parents=True, exist_ok=True)
    baseline_path = write_json(baseline, output_dir / "northstar-baseline.json")
    write_json(demonstrated, output_dir / "northstar-after-change.json")
    delta = compare_runs(baseline.as_dict(), demonstrated.as_dict())
    write_markdown(demonstrated, output_dir / "northstar-report.md", delta)
    write_html(demonstrated, output_dir / "northstar-report.html", delta)
    console.print(f"Northstar Engineering synthetic demo complete. Baseline: {baseline_path}; reports: {output_dir}")
    _show(demonstrated)
    raise typer.Exit(_exit_for(demonstrated, False))


def main() -> None:
    app()


if __name__ == "__main__":
    main()

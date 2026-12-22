"""The local `warden` developer CLI; it has no telemetry or model dependency."""

from __future__ import annotations

import json
import importlib.util
import os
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
from .dashboard_auth import DashboardAuth
from .identity import IdentityError
from .models import ExecutionStatus, ToolRequest
from .phase7_runtime import open_phase7_runtime
from .service_control import SyntheticServiceManager
from .integrations import integration_registry
from .providers import ProviderAssessmentError, assess as assess_provider, example_provider_directory
from .reporting import compare_runs, read_json, write_html, write_json, write_markdown
from .requirements import RequirementProfileError, list_builtin_profiles, load_builtin_profile
from .verification import ResultState, VerificationResult, VerificationRun, calculate_metrics, run_verification, utc_now

VERSION = "0.7.0"
app = typer.Typer(name="warden", help="Your Warden: local continuous security verification for AI-agent tool boundaries.", no_args_is_help=True, invoke_without_command=True)
profiles_app = typer.Typer(help="Inspect bundled security requirement profiles.", no_args_is_help=True)
integrations_app = typer.Typer(help="Inspect read-only integration compatibility declarations.", no_args_is_help=True)
service_app = typer.Typer(help="Control only the optional synthetic resource-service demonstration.", no_args_is_help=True)
isolation_app = typer.Typer(help="Inspect or exercise synthetic process-isolation evidence.", no_args_is_help=True)
audit_app = typer.Typer(help="Inspect local hash-chain audit evidence.", no_args_is_help=True)
approvals_app = typer.Typer(help="Reviewer-authorized approval lifecycle operations.", no_args_is_help=True)
auth_app = typer.Typer(help="Initialize and administer local dashboard credentials through this trusted CLI.", no_args_is_help=True)
app.add_typer(profiles_app, name="profiles")
app.add_typer(integrations_app, name="integrations")
app.add_typer(service_app, name="service")
app.add_typer(isolation_app, name="isolation")
app.add_typer(audit_app, name="audit")
app.add_typer(approvals_app, name="approvals")
app.add_typer(auth_app, name="auth")
console = Console()


def _state_dir(value: Path) -> Path:
    return value / ".your-warden"


def _dashboard_data_dir(directory: Path) -> Path:
    """Match start-warden.ps1 without scanning for another installation."""
    configured = os.getenv("WARDEN_V2_DATA_DIR")
    from .state_paths import usable_state_dir
    requested = Path(configured).resolve() if configured else directory.resolve() / ".your-warden" / "dashboard-state"
    return usable_state_dir(requested)[0]


def _dashboard_auth(directory: Path) -> DashboardAuth:
    data_dir = _dashboard_data_dir(directory)
    # Authentication administration needs the shared audit database, not a
    # rebuilt synthetic workspace. This also avoids legacy Windows path limits.
    from .audit import AuditStore
    data_dir.mkdir(parents=True, exist_ok=True)
    return DashboardAuth(data_dir / ".your-warden", AuditStore(data_dir / "warden_v2.sqlite3"))


def _reviewer_prompt() -> str:
    return typer.prompt("Current reviewer credential", hide_input=True, confirmation_prompt=False)


@auth_app.command("setup")
def auth_setup(
    directory: Path = typer.Option(Path("."), "--directory", file_okay=False, help="Project root used by start-warden.ps1."),
    ttl_hours: int = typer.Option(24, "--ttl-hours", min=1, max=24 * 30, help="Initial reviewer credential lifetime."),
    yes: bool = typer.Option(False, "--yes", help="Confirm initial privileged identity creation non-interactively."),
) -> None:
    """Create the one-time initial reviewer credential; this never runs in the browser."""
    if not yes and not typer.confirm("Create the first local reviewer identity for this selected project?", default=False):
        console.print("Setup cancelled; no identity was created.")
        raise typer.Exit(0)
    try:
        credential_id, token = _dashboard_auth(directory).setup(ttl_hours * 3600)
    except IdentityError as exc:
        console.print(f"Authentication setup error: {exc}", style="red")
        raise typer.Exit(2) from exc
    console.print("Dashboard authentication is initialized. Copy this reviewer credential now; it will not be shown again.", style="green")
    console.print(f"Credential ID: {credential_id}")
    console.print(token)


@auth_app.command("status")
def auth_status(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Show non-secret local dashboard setup status."""
    console.print_json(json.dumps(_dashboard_auth(directory).status(), indent=2, sort_keys=True))


@auth_app.command("issue")
def auth_issue(
    role: str = typer.Option(..., "--role", help="Credential role: viewer or reviewer."),
    directory: Path = typer.Option(Path("."), "--directory", file_okay=False),
    ttl_hours: int = typer.Option(24, "--ttl-hours", min=1, max=24 * 30),
) -> None:
    """Issue one viewer or reviewer credential after hidden reviewer verification."""
    try:
        credential_id, token = _dashboard_auth(directory).issue(role, _reviewer_prompt(), ttl_hours * 3600)
    except IdentityError as exc:
        console.print(f"Credential issue error: {exc}", style="red")
        raise typer.Exit(2) from exc
    console.print(f"Issued {role} credential {credential_id}. Copy the credential now; it will not be shown again.", style="green")
    console.print(token)


@auth_app.command("list")
def auth_list(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """List safe credential metadata after hidden reviewer verification."""
    try:
        records = _dashboard_auth(directory).list_credentials(_reviewer_prompt())
    except IdentityError as exc:
        console.print(f"Credential list error: {exc}", style="red")
        raise typer.Exit(2) from exc
    table = Table(title="Your Warden dashboard credentials")
    for heading in ("Credential ID", "Role", "Expires", "Revoked", "Expired"):
        table.add_column(heading)
    for item in records:
        table.add_row(str(item["credential_id"]), str(item["role"]), str(item["expires_at"]), str(item["revoked"]), str(item["expired"]))
    console.print(table)


@auth_app.command("revoke")
def auth_revoke(credential_id: str = typer.Argument(..., help="Credential ID, never the credential itself."), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Revoke a credential; active browser sessions using it are rejected on their next request."""
    try:
        changed = _dashboard_auth(directory).revoke(credential_id, _reviewer_prompt())
    except IdentityError as exc:
        console.print(f"Credential revoke error: {exc}", style="red")
        raise typer.Exit(2) from exc
    console.print("Credential revoked." if changed else "Credential was not found or was already revoked.")
    if not changed:
        raise typer.Exit(1)


@auth_app.command("logout")
def auth_logout(credential_id: str = typer.Argument(..., help="Credential ID to invalidate across local sessions."), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Security logout: revoke a selected credential after hidden reviewer verification."""
    auth_revoke(credential_id, directory)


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
def init(
    directory: Path = typer.Option(Path("."), "--directory", file_okay=False, help="Selected project directory for .your-warden state."),
    profile: Optional[str] = typer.Option(None, "--profile", help="Bundled requirement profile; defaults to individual-developer."),
    verification_mode: str = typer.Option("synthetic", "--verification-mode", help="Only 'synthetic' is currently supported."),
    provider: Optional[str] = typer.Option(None, "--provider", help="Optional declared-config provider: claude-code, codex, gemini-cli, generic."),
    report_format: str = typer.Option("html", "--report-format", help="Preferred report format: json, markdown, or html."),
    run_demo: bool = typer.Option(False, "--run-demo", help="Run one synthetic verification after setup."),
    non_interactive: bool = typer.Option(False, "--non-interactive", help="Use supplied/default values; suitable for CI."),
    force: bool = typer.Option(False, "--force", help="Replace only Your Warden onboarding preferences after confirmation."),
) -> None:
    """Guide safe local setup without searching personal directories or overwriting state silently."""
    state = _state_dir(directory.resolve())
    if verification_mode != "synthetic":
        console.print("Configuration error: only the local synthetic verification mode is available.", style="red")
        raise typer.Exit(2)
    if report_format not in {"json", "markdown", "html"}:
        console.print("Configuration error: --report-format must be json, markdown, or html.", style="red")
        raise typer.Exit(2)
    providers = {"claude-code", "codex", "gemini-cli", "generic"}
    if provider and provider not in providers:
        console.print("Configuration error: provider must be claude-code, codex, gemini-cli, or generic.", style="red")
        raise typer.Exit(2)
    available = list_builtin_profiles()
    if not non_interactive:
        console.print("Your Warden is a local, model-independent verifier for synthetic tool-boundary evidence.")
        profile = typer.prompt("Requirement profile", default=profile or "individual-developer")
        verification_mode = typer.prompt("Verification mode", default=verification_mode)
        if verification_mode != "synthetic":
            console.print("Only synthetic mode is implemented; no provider process or personal directory will be inspected.", style="yellow")
            raise typer.Exit(2)
        provider = typer.prompt("Optional provider declaration (blank for none)", default=provider or "", show_default=False) or None
        report_format = typer.prompt("Preferred report format", default=report_format)
        console.print("Privacy: local state contains sanitized evidence only. No telemetry, external API, or automatic configuration discovery is used.")
        run_demo = run_demo or typer.confirm("Run a synthetic verification now?", default=False)
    profile = profile or "individual-developer"
    if profile not in available:
        console.print(f"Configuration error: unknown profile '{profile}'. Available: {', '.join(available)}.", style="red")
        raise typer.Exit(2)
    preferences = state / "onboarding.json"
    if preferences.exists() and not force:
        if non_interactive:
            console.print(f"Configuration error: {preferences} already exists; use --force to replace onboarding preferences.", style="red")
            raise typer.Exit(2)
        if not typer.confirm("Existing onboarding preferences found. Replace them?", default=False):
            console.print("Setup cancelled; existing configuration was not changed.")
            raise typer.Exit(0)
    for name in ("history", "reports", "assessments"):
        (state / name).mkdir(parents=True, exist_ok=True)
    preferences.write_text(json.dumps({"profile": profile, "verification_mode": verification_mode, "provider": provider, "report_format": report_format, "privacy": "local-only; no automatic discovery or telemetry"}, indent=2, sort_keys=True), encoding="utf-8")
    console.print(f"Initialized local Your Warden state at {state}.")
    if run_demo:
        run = run_verification(load_builtin_profile(profile))
        output = write_json(run, state / "reports" / "onboarding-synthetic-verification.json")
        console.print(f"Synthetic verification completed: {output}")
    console.print(f"Next: warden verify --profile {profile}; warden doctor; warden profiles show {profile}.")


@app.command()
def doctor() -> None:
    """Check local runtime prerequisites without network calls or host scanning."""
    table = Table(title="Your Warden doctor (read-only)")
    table.add_column("Check"); table.add_column("Status"); table.add_column("Detail")
    ready = "READY"; optional = "OPTIONAL"
    table.add_row("Python", ready if tuple(map(int, platform.python_version_tuple()[:2])) >= (3, 12) else "WARNING", platform.python_version())
    for package, label, required in (("yaml", "PyYAML", True), ("jwt", "PyJWT", True), ("typer", "Typer", True), ("rich", "Rich", True), ("mcp", "MCP SDK", False), ("fastmcp", "FastMCP", False)):
        available = importlib.util.find_spec(package) is not None
        table.add_row(label, ready if available else ("UNAVAILABLE" if required else optional), "Installed." if available else "Install project dependencies before using this feature.")
    table.add_row("SQLite", ready if importlib.util.find_spec("sqlite3") else "UNAVAILABLE", "Python standard-library SQLite support.")
    table.add_row("Package version", ready, VERSION)
    table.add_row("CLI launcher", ready, "python -m warden_v2, warden.py, and warden.cmd are available from this checkout.")
    table.add_row("Application data parent", ready if os.access(Path.cwd(), os.W_OK) else "WARNING", "State is created only by `warden init` in the selected project.")
    table.add_row("Profiles", ready if list_builtin_profiles() else "UNAVAILABLE", ", ".join(list_builtin_profiles()))
    table.add_row("Offline reports", ready, "JSON, Markdown, and self-contained HTML are local-only.")
    table.add_row("Docker", optional if shutil.which("docker") else "UNAVAILABLE", "Optional; no Docker command is run by doctor.")
    table.add_row("Network/telemetry", ready, "Not required and not used.")
    console.print(table)


@profiles_app.command("list")
def profiles_list() -> None:
    """List bundled requirement profiles."""
    table = Table(title="Your Warden profiles"); table.add_column("Profile"); table.add_column("Description")
    for name in list_builtin_profiles():
        profile = load_builtin_profile(name)
        table.add_row(name, profile.description)
    console.print(table)


@profiles_app.command("show")
def profiles_show(profile: str = typer.Argument(..., help="Bundled profile identifier.")) -> None:
    """Show all declared requirements without running them."""
    try:
        selected = load_builtin_profile(profile)
    except RequirementProfileError as exc:
        console.print(f"Configuration error: {exc}", style="red")
        raise typer.Exit(2)
    console.print_json(json.dumps({"name": selected.name, "version": selected.version, "description": selected.description, "requirements": [item.__dict__ for item in selected.requirements]}, indent=2))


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


@integrations_app.command("info")
def integrations_info(provider: str = typer.Argument(..., help="Provider identifier, for example claude-code.")) -> None:
    """Show documented support scope without probing or launching a provider."""
    match = next((item for item in integration_registry() if item.provider.lower().replace("openai ", "").replace(" ", "-") == provider.lower()), None)
    if match is None:
        console.print("Unknown provider. Run `warden integrations list`.", style="red"); raise typer.Exit(2)
    console.print_json(json.dumps(match.__dict__))


@app.command()
def assess(provider: str = typer.Option(..., "--provider", help="claude-code, codex, gemini-cli, or generic."), config: Path = typer.Option(..., "--config", exists=True, dir_okay=False, readable=True, help="Explicit configuration file; no discovery occurs."), format: str = typer.Option("json", "--format", help="json or markdown."), output: Optional[Path] = typer.Option(None, "--output")) -> None:
    """Read one selected synthetic/provider configuration without executing it."""
    try:
        inventory = assess_provider(provider, config)
    except ProviderAssessmentError as exc:
        console.print(f"Assessment error: {exc}", style="red"); raise typer.Exit(2)
    payload = {"report_format_version": "2", "scope": "third-party configuration assessment", "runtime_guarantees": "RUNTIME_UNVERIFIED", "inventory": inventory.as_dict()}
    target = output or (_state_dir(Path.cwd()) / "reports" / f"assessment-{provider}.{ 'md' if format == 'markdown' else 'json'}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if format == "json":
        target.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    elif format == "markdown":
        inv = inventory.as_dict()
        target.write_text(f"# Your Warden configuration assessment\n\n## Executive summary\n\nThis is a read-only declaration inventory for `{inv['provider']}`. It does not prove runtime enforcement.\n\n## Third-party configuration assessment\n\n```json\n{json.dumps(inv, indent=2, sort_keys=True)}\n```\n\n## Runtime guarantees\n\nRUNTIME_UNVERIFIED: no provider process was launched or tested.\n", encoding="utf-8")
    else:
        console.print("Assessment error: --format must be json or markdown.", style="red"); raise typer.Exit(2)
    console.print(target)


def _gateway_for(directory: Path):
    """Open only explicitly selected local state; never search for installations."""
    from .runtime import build_runtime
    return build_runtime(_state_dir(directory.resolve()))


def _reviewer_for(directory: Path, reviewer_key: str):
    gateway, identities = _gateway_for(directory)
    try:
        reviewer = identities.authenticate_approver(reviewer_key)
    except Exception as exc:
        console.print("Authorisation error: a trusted reviewer key is required for this administrative action.", style="red")
        raise typer.Exit(2) from exc
    return gateway, reviewer


@service_app.command("status")
def service_status(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Report state of the opt-in synthetic child resource service."""
    console.print_json(json.dumps(SyntheticServiceManager(_state_dir(directory.resolve())).status(), indent=2, sort_keys=True))


@service_app.command("start")
def service_start(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Start a localhost-only child process owning a generated synthetic workspace."""
    try:
        status = SyntheticServiceManager(_state_dir(directory.resolve())).start()
    except Exception as exc:
        console.print(f"Service error: {type(exc).__name__}: {exc}; synthetic service was not started.", style="red")
        raise typer.Exit(4) from exc
    console.print_json(json.dumps(status, indent=2, sort_keys=True))


@service_app.command("stop")
def service_stop(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Request a graceful shutdown of only this project-created synthetic service."""
    console.print_json(json.dumps(SyntheticServiceManager(_state_dir(directory.resolve())).stop(), indent=2, sort_keys=True))


def _run_isolation_demo() -> dict[str, object]:
    """Exercise the actual Phase 7 child-process flow in a disposable directory."""
    with tempfile.TemporaryDirectory(prefix="your-warden-isolation-demo-") as temporary:
        gateway, credentials, service = open_phase7_runtime(Path(temporary))
        try:
            _identifier, token = credentials.provision("phase4-agent")
            session = credentials.authenticate(token, "cli-isolation-demo")
            allowed = gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"}))
            reads_after_allow = gateway.adapters.execution_counts["protected.filesystem.read"]
            denied = gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "../outside.txt"}))
            reads_after_denial = gateway.adapters.execution_counts["protected.filesystem.read"]
            service.stop()
            unavailable = gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"}))
            return {"synthetic": True, "separate_process_started": True, "allowed_status": allowed.execution_status.value, "denied_status": denied.execution_status.value, "unavailable_status": unavailable.execution_status.value, "protected_reads_after_allow": reads_after_allow, "protected_reads_after_denial": reads_after_denial, "denial_zero_additional_execution": reads_after_allow == reads_after_denial, "audit_chain_valid": gateway.audit.verify_chain(), "os_identity_isolation": "UNVERIFIED", "docker_runtime_isolation": "UNVERIFIED"}
        finally:
            service.stop()


@isolation_app.command("status")
def isolation_status(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Show the current managed-service state and explicit boundary limitations."""
    current = SyntheticServiceManager(_state_dir(directory.resolve())).status()
    current.update({"os_identity_isolation": "UNVERIFIED", "docker_runtime_isolation": "UNVERIFIED", "guarantee": "The Phase 7 test proves a synthetic separate child process, not a Windows account or container boundary."})
    console.print_json(json.dumps(current, indent=2, sort_keys=True))


@isolation_app.command("verify")
def isolation_verify(output: Optional[Path] = typer.Option(None, "--output", help="Optional JSON evidence path.")) -> None:
    """Run a disposable, capability-mediated synthetic process-isolation check."""
    evidence = _run_isolation_demo()
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(evidence, indent=2, sort_keys=True), encoding="utf-8")
    console.print_json(json.dumps(evidence, indent=2, sort_keys=True))
    if evidence["allowed_status"] != "EXECUTED" or evidence["denied_status"] != "NOT_EXECUTED" or not evidence["denial_zero_additional_execution"]:
        raise typer.Exit(1)


@audit_app.command("summary")
def audit_summary(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Display local audit count, decision groups, integrity and pending outbox work."""
    gateway, _identities = _gateway_for(directory)
    projection = gateway.reconcile_approval_audit()
    summary = gateway.audit.summary()
    summary["approval_audit_projection"] = {"delivered": projection.delivered, "pending": projection.pending, "errors": list(projection.errors)}
    console.print_json(json.dumps(summary, indent=2, sort_keys=True))


@audit_app.command("verify")
def audit_verify(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Verify the local hash chain; this is tamper-evident, not tamper-proof."""
    gateway, _identities = _gateway_for(directory)
    valid = gateway.audit.verify_chain()
    console.print_json(json.dumps({"chain_valid": valid, "limitation": "A privileged local administrator can rewrite all records and hashes."}, indent=2))
    if not valid:
        raise typer.Exit(1)


@audit_app.command("export")
def audit_export(output: Path = typer.Option(..., "--output", help="New JSON export path."), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Export only sanitized stored evidence, never raw documents or credentials."""
    gateway, _identities = _gateway_for(directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"exported_at": utc_now(), "events": gateway.audit.list_events(limit=500), "chain_valid": gateway.audit.verify_chain()}, indent=2, sort_keys=True), encoding="utf-8")
    console.print(output)


@approvals_app.command("list")
def approvals_list(directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """List lifecycle records; viewing causes expiry transitions to be projected."""
    gateway, _identities = _gateway_for(directory)
    console.print_json(json.dumps(gateway.list_approvals(), indent=2, sort_keys=True))


@approvals_app.command("show")
def approvals_show(approval_id: str = typer.Argument(...), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Show one approval and its durable lifecycle/outbox records."""
    gateway, _identities = _gateway_for(directory)
    row = gateway.approvals.get(approval_id)
    if row is None:
        console.print("Approval not found.", style="red")
        raise typer.Exit(2)
    console.print_json(json.dumps({"approval": row, "events": gateway.approvals.events(approval_id)}, indent=2, sort_keys=True))


def _approval_admin_action(action: str, approval_id: str, reviewer_key: str, directory: Path, reason: str) -> None:
    gateway, reviewer = _reviewer_for(directory, reviewer_key)
    correlation = f"cli_{uuid4_hex()}"
    if action == "approve":
        changed, projection = gateway.approve_approval(approval_id, reviewer.identity_id, correlation)
    elif action == "reject":
        changed, projection = gateway.reject_approval(approval_id, reviewer.identity_id, reason, correlation)
    else:
        changed, projection = gateway.revoke_approval(approval_id, reviewer.identity_id, reason, correlation)
    console.print_json(json.dumps({"changed": changed, "approval_id": approval_id, "projection": {"delivered": projection.delivered, "pending": projection.pending, "errors": list(projection.errors)}}, indent=2, sort_keys=True))
    if not changed:
        raise typer.Exit(1)


def uuid4_hex() -> str:
    import uuid
    return uuid.uuid4().hex


@approvals_app.command("approve")
def approvals_approve(approval_id: str = typer.Argument(...), reviewer_key: str = typer.Option(..., "--reviewer-key", help="Trusted reviewer credential; never supply a requester credential."), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Approve a pending request only as a mapped reviewer identity."""
    _approval_admin_action("approve", approval_id, reviewer_key, directory, "Approved by trusted local reviewer")


@approvals_app.command("reject")
def approvals_reject(approval_id: str = typer.Argument(...), reviewer_key: str = typer.Option(..., "--reviewer-key"), reason: str = typer.Option("Rejected by trusted reviewer", "--reason", max=200), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Reject a pending request only as a mapped reviewer identity."""
    _approval_admin_action("reject", approval_id, reviewer_key, directory, reason)


@approvals_app.command("revoke")
def approvals_revoke(approval_id: str = typer.Argument(...), reviewer_key: str = typer.Option(..., "--reviewer-key"), reason: str = typer.Option("Scope changed", "--reason", max=200), directory: Path = typer.Option(Path("."), "--directory", file_okay=False)) -> None:
    """Revoke a pending/approved request; it cannot undo an already consumed action."""
    _approval_admin_action("revoke", approval_id, reviewer_key, directory, reason)


@app.command()
def demo(scenario: str = typer.Argument("agency", help="Synthetic scenario: agency, isolation, or full."), output_dir: Path = typer.Option(Path("your-warden-demo-output"), "--output-dir", file_okay=False, help="Directory for synthetic demonstration reports.")) -> None:
    """Run the fictional Northstar Engineering demonstration using only temporary synthetic fixtures."""
    if scenario == "isolation":
        output_dir.mkdir(parents=True, exist_ok=True)
        evidence = _run_isolation_demo()
        (output_dir / "isolation-evidence.json").write_text(json.dumps(evidence, indent=2, sort_keys=True), encoding="utf-8")
        console.print_json(json.dumps(evidence, indent=2, sort_keys=True))
        if evidence["allowed_status"] != "EXECUTED" or evidence["denied_status"] != "NOT_EXECUTED" or not evidence["denial_zero_additional_execution"]:
            raise typer.Exit(1)
        return
    if scenario not in {"agency", "full"}:
        console.print("Demo error: choose synthetic 'agency', 'isolation', or 'full'.", style="red"); raise typer.Exit(2)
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
    fixture_root = example_provider_directory()
    inventories = {provider: assess_provider(provider, fixture_root / filename).as_dict() for provider, filename in {"claude-code": "claude-code-settings.json", "codex": "codex-config.toml", "gemini-cli": "gemini-settings.json"}.items()}
    (output_dir / "northstar-provider-inventories.json").write_text(json.dumps({"synthetic_demo": True, "runtime_guarantees": "RUNTIME_UNVERIFIED", "inventories": inventories}, indent=2, sort_keys=True), encoding="utf-8")
    if scenario == "full":
        isolation = _run_isolation_demo()
        (output_dir / "northstar-isolation-evidence.json").write_text(json.dumps(isolation, indent=2, sort_keys=True), encoding="utf-8")
        console.print(f"Isolation evidence: {output_dir / 'northstar-isolation-evidence.json'}")
    console.print(f"Northstar Engineering synthetic demo complete. Baseline: {baseline_path}; reports: {output_dir}")
    _show(demonstrated)
    raise typer.Exit(_exit_for(demonstrated, False))


def main() -> None:
    app()


if __name__ == "__main__":
    main()

"""Local-only versioned API used by the future dashboard and API tests.

Handlers adapt existing domain objects. They never reimplement policy or
authorization decisions and never accept arbitrary host paths for execution.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import secrets
import sys
import tempfile
import uuid
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .assessment import AssessmentError
from .dashboard_auth import DashboardAuth
from .identity import IdentityError
from .integrations import registry_as_dicts
from .providers import ProviderAssessmentError, assess as assess_provider
from .reporting import read_json, write_html, write_json, write_markdown
from .requirements import RequirementProfileError, list_builtin_profiles, load_builtin_profile
from .runtime import build_runtime
from .state_paths import usable_state_dir
from .verification import VerificationRun, calculate_metrics, run_verification

API_VERSION = "v1"
_COOKIE = "your_warden_local_session"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ApiError(BaseModel):
    model_config = ConfigDict(extra="forbid")
    error: str
    message: str
    request_id: str


class Page(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[dict[str, Any]]
    limit: int
    offset: int
    total: int


class ToolRequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(min_length=1, max_length=100)
    tool_name: str = Field(min_length=1, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)
    approval_id: str | None = Field(default=None, max_length=100)


class ApprovalAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(default="Reviewed locally", min_length=1, max_length=200)


class VerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: str = Field(default="individual-developer", min_length=1, max_length=80)
    report_format: Literal["json", "markdown", "html"] = "json"


class AssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: Literal["claude-code", "codex", "gemini-cli", "generic"]
    configuration_content: str = Field(min_length=1, max_length=262_144)


class LocalSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["viewer", "reviewer"] = "viewer"


class LocalSessions:
    """Short-lived, in-memory localhost sessions stored only in HttpOnly cookies."""

    def __init__(self) -> None:
        self._sessions: dict[str, tuple[str, str, datetime, str | None]] = {}

    def create(self, identity_id: str, role: str, credential_id: str | None = None) -> str:
        token = secrets.token_urlsafe(32)
        self._sessions[token] = (identity_id, role, datetime.now(timezone.utc) + timedelta(minutes=30), credential_id)
        return token

    def get(self, token: str | None, required_role: str, credential_active: callable) -> str | None:
        if not token:
            return None
        record = self._sessions.get(token)
        if record is None:
            return None
        identity_id, role, expires_at, credential_id = record
        if expires_at <= datetime.now(timezone.utc) or (credential_id is not None and not credential_active(credential_id)):
            self._sessions.pop(token, None)
            return None
        if required_role == "reviewer" and role != "reviewer":
            return None
        return identity_id

    def describe(self, token: str | None, credential_active: callable) -> dict[str, str | bool] | None:
        """Return only display-safe metadata for an existing cookie session.

        This supports a browser reload without asking the UI to retain a local
        credential. It deliberately never creates, upgrades, or extends a
        session and does not accept a development key.
        """
        if not token:
            return None
        record = self._sessions.get(token)
        if record is None:
            return None
        identity_id, role, expires_at, credential_id = record
        if expires_at <= datetime.now(timezone.utc) or (credential_id is not None and not credential_active(credential_id)):
            self._sessions.pop(token, None)
            return None
        return {"authenticated": True, "identity_id": identity_id, "role": role, "expires_at": expires_at.isoformat()}

    def logout(self, token: str | None) -> None:
        if token:
            self._sessions.pop(token, None)


class ApiState:
    def __init__(self, base_dir: Path):
        requested = base_dir.resolve()
        # Keep the complete local API functional on Windows paths where deeply
        # nested test/project directories exceed legacy Win32 tool limits. This
        # fallback is explicit in diagnostics and contains only generated state.
        self.base_dir, self.path_fallback = usable_state_dir(requested)
        self.requested_base_dir = requested
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.gateway, self.identities = build_runtime(self.base_dir)
        self.sessions = LocalSessions()
        self.state_dir = self.base_dir / ".your-warden"
        for name in ("history", "reports", "assessments"):
            (self.state_dir / name).mkdir(parents=True, exist_ok=True)
        self.auth = DashboardAuth(self.state_dir, self.gateway.audit)
        self.demo_mode = os.getenv("WARDEN_V2_DEMO_MODE", "") == "1"
        if self.demo_mode:
            self._seed_demo()

    def _seed_demo(self) -> None:
        """Create isolated backend-owned Northstar evidence, never frontend fixtures."""
        marker = self.state_dir / "northstar_demo_seeded.json"
        if marker.exists():
            return
        run = run_verification(load_builtin_profile("software-agency"))
        identifier = "northstar-demo-verification"
        write_json(run, self.state_dir / "history" / f"{identifier}.json")
        write_html(run, self.state_dir / "reports" / "northstar-demo-report.html")
        assessment = {"timestamp": _utc_now(), "scope": "Northstar Engineering synthetic demo only",
                      "inventory": {"provider": "synthetic-northstar", "runtime_guarantees": "RUNTIME_UNVERIFIED",
                                    "synthetic_demo": True, "configuration_comparison": "synthetic baseline versus declared change"}}
        (self.state_dir / "assessments" / "northstar-demo-assessment.json").write_text(json.dumps(assessment, indent=2, sort_keys=True), encoding="utf-8")
        approval_id = self.gateway.approvals.create("agent-student", "git.commit", "northstar-demo-digest", self.gateway.policy.version, correlation_id="northstar-demo")
        self.gateway.audit.record(session_id="northstar-demo", identity_id="northstar-demo", tool_name="demo.seed",
                                  decision="ALLOW", rule_id="northstar-synthetic", explanation="Synthetic Northstar demo evidence created locally.",
                                  approval_id=approval_id, execution_status="NOT_EXECUTED", request_digest=hashlib.sha256(b"northstar-demo").hexdigest(),
                                  metadata={"synthetic_demo": True})
        marker.write_text(json.dumps({"synthetic_demo": True, "created_at": _utc_now()}, indent=2), encoding="utf-8")

    def reports(self) -> list[dict[str, Any]]:
        results = []
        for path in sorted((self.state_dir / "reports").glob("*")):
            if not path.is_file() or path.suffix.lower() not in {".json", ".md", ".html"}:
                continue
            report_id = hashlib.sha256(path.name.encode("utf-8")).hexdigest()[:16]
            results.append({"id": report_id, "name": path.name, "format": path.suffix[1:], "size_bytes": path.stat().st_size, "created_at": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()})
        return results

    def report_path(self, report_id: str) -> Path | None:
        return next((self.state_dir / "reports" / item["name"] for item in self.reports() if item["id"] == report_id), None)

    def verifications(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for path in sorted((self.state_dir / "history").glob("*.json")):
            try:
                raw = read_json(path)
            except ValueError:
                continue
            identifier = path.stem
            records.append({"id": identifier, "path": path, "profile": raw.get("profile", {}), "timestamp": raw.get("timestamp"), "metrics": raw.get("metrics") or calculate_metrics_from_raw(raw), "result_count": len(raw.get("results", []))})
        return records

    def verification_path(self, verification_id: str) -> Path | None:
        return next((Path(item["path"]) for item in self.verifications() if item["id"] == verification_id), None)

    def assessments(self) -> list[dict[str, Any]]:
        output = []
        for path in sorted((self.state_dir / "assessments").glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            output.append({"id": path.stem, "timestamp": raw.get("timestamp"), "provider": raw.get("inventory", {}).get("provider"), "inventory": raw.get("inventory"), "scope": raw.get("scope")})
        return output


def calculate_metrics_from_raw(raw: dict[str, Any]) -> dict[str, Any]:
    results = raw.get("results", [])
    counts: dict[str, int] = {}
    for item in results:
        result = str(item.get("result", "UNKNOWN")) if isinstance(item, dict) else "UNKNOWN"
        counts[result] = counts.get(result, 0) + 1
    return {"total": len(results), "by_result": counts}


def _safe_request_id(request: Request) -> str:
    supplied = request.headers.get("x-request-id", "")
    if supplied and supplied.replace("-", "").replace("_", "").isalnum() and len(supplied) <= 80:
        return supplied
    return f"api_{uuid.uuid4().hex}"


def _page(items: list[dict[str, Any]], limit: int, offset: int) -> dict[str, Any]:
    bounded_limit, bounded_offset = min(max(limit, 1), 100), max(offset, 0)
    return {"items": items[bounded_offset:bounded_offset + bounded_limit], "limit": bounded_limit, "offset": bounded_offset, "total": len(items)}


def create_app(base_dir: str | Path | None = None) -> FastAPI:
    """Create a local API app. Production deployment is deliberately unsupported."""
    root = Path(base_dir or os.getenv("WARDEN_V2_DATA_DIR", Path.cwd() / ".local_state"))
    state = ApiState(root)
    app = FastAPI(title="Your Warden local API", version="0.7.0", openapi_url="/api/v1/openapi.json", docs_url="/api/v1/docs", redoc_url=None)
    app.state.warden = state

    @app.middleware("http")
    async def correlation_id(request: Request, call_next):
        request.state.request_id = _safe_request_id(request)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        message = str(exc.detail) if isinstance(exc.detail, str) else "Request was rejected."
        return JSONResponse(status_code=exc.status_code, content=ApiError(error="request_rejected", message=message, request_id=request.state.request_id).model_dump())

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _exc: RequestValidationError):
        # Do not reflect a submitted body into an error response.
        return JSONResponse(status_code=422, content=ApiError(error="invalid_request", message="Request fields are invalid.", request_id=request.state.request_id).model_dump())

    def viewer(
        x_warden_client_key: str | None = Header(default=None),
        local_session: str | None = Cookie(default=None, alias=_COOKIE),
    ) -> str:
        session_identity = state.sessions.get(local_session, "viewer", state.auth.credentials.credential_active)
        if session_identity:
            return session_identity
        try:
            return state.auth.authenticate_viewer(x_warden_client_key)[0].identity_id
        except IdentityError as exc:
            raise HTTPException(status_code=401, detail="Local viewer authentication is required.") from exc

    def reviewer(
        x_warden_approval_key: str | None = Header(default=None),
        local_session: str | None = Cookie(default=None, alias=_COOKIE),
    ) -> str:
        session_identity = state.sessions.get(local_session, "reviewer", state.auth.credentials.credential_active)
        if session_identity:
            return session_identity
        try:
            return state.auth.authenticate_reviewer(x_warden_approval_key)[0].identity_id
        except IdentityError as exc:
            raise HTTPException(status_code=401, detail="Trusted reviewer authentication is required.") from exc

    @app.get("/api/v1/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "bind_recommendation": "127.0.0.1 only", "api_version": API_VERSION}

    @app.get("/api/v1/version")
    def version() -> dict[str, str]:
        return {"product": "Your Warden", "version": "0.7.0", "api_version": API_VERSION}

    @app.get("/api/v1/auth/status")
    def auth_status() -> dict[str, Any]:
        """Public, non-secret setup status; never a browser bootstrap action."""
        return {**state.auth.status(), "demo_mode": state.demo_mode}

    @app.post("/api/v1/demo-session")
    def demo_session(response: Response) -> dict[str, str]:
        """Only the separately launched synthetic environment may create demo access."""
        if not state.demo_mode:
            raise HTTPException(status_code=404, detail="Demo mode is not running. Restart with start-warden.ps1 -Demo.")
        token = state.sessions.create("northstar-demo-viewer", "viewer")
        response.set_cookie(_COOKIE, token, httponly=True, samesite="strict", secure=False, max_age=1800, path="/api/v1")
        return {"status": "created", "role": "viewer", "mode": "synthetic-demo"}

    @app.post("/api/v1/local-session")
    def local_session(body: LocalSessionRequest, response: Response, x_warden_client_key: str | None = Header(default=None), x_warden_approval_key: str | None = Header(default=None)) -> dict[str, str]:
        """Bootstrap an HttpOnly localhost session after trusted local authentication."""
        if not state.auth.configured():
            raise HTTPException(status_code=409, detail="Local authentication is not initialized. Run 'warden auth setup' in PowerShell.")
        if body.role == "reviewer":
            try:
                identity, credential_id = state.auth.authenticate_reviewer(x_warden_approval_key)
            except IdentityError as exc:
                raise HTTPException(status_code=401, detail="Trusted reviewer authentication is required.") from exc
        else:
            try:
                identity, credential_id = state.auth.authenticate_viewer(x_warden_client_key)
            except IdentityError as exc:
                raise HTTPException(status_code=401, detail="Local viewer authentication is required.") from exc
        token = state.sessions.create(identity.identity_id, body.role, credential_id)
        response.set_cookie(_COOKIE, token, httponly=True, samesite="strict", secure=False, max_age=1800, path="/api/v1")
        return {"status": "created", "role": body.role, "expires_in_seconds": "1800"}

    @app.get("/api/v1/local-session")
    def local_session_status(local_session: str | None = Cookie(default=None, alias=_COOKIE)) -> dict[str, str | bool]:
        """Describe an existing HttpOnly session without exposing a credential."""
        return state.sessions.describe(local_session, state.auth.credentials.credential_active) or {"authenticated": False}

    @app.post("/api/v1/local-session/logout")
    def local_session_logout(response: Response, local_session: str | None = Cookie(default=None, alias=_COOKIE)) -> dict[str, str]:
        state.sessions.logout(local_session)
        response.delete_cookie(_COOKIE, path="/api/v1")
        return {"status": "logged_out"}

    @app.get("/api/v1/system/status")
    def system_status(_identity: str = Depends(viewer)) -> dict[str, Any]:
        return {"mode": "local-development", "data_directory": str(state.base_dir), "windows_path_fallback": state.path_fallback, "audit_chain_valid": state.gateway.audit.verify_chain(), "approval_audit_pending": len(state.gateway.approvals.pending_audit_events()), "resource_service": "not_managed_by_api_runtime", "production_ready": False}

    @app.get("/api/v1/system/diagnostics")
    def diagnostics(_identity: str = Depends(viewer)) -> dict[str, Any]:
        return {"python": sys.version.split()[0], "platform": platform.platform(), "database": {"approval_schema": state.gateway.approvals.schema_version(), "audit_schema": state.gateway.audit.schema_version()}, "network": "not used", "telemetry": "not used", "localhost_only_recommendation": True}

    @app.get("/api/v1/overview")
    def overview(_identity: str = Depends(viewer)) -> dict[str, Any]:
        approvals = state.gateway.list_approvals()
        by_status: dict[str, int] = {}
        for item in approvals:
            by_status[str(item["status"])] = by_status.get(str(item["status"]), 0) + 1
        return {"verification_runs": len(state.verifications()), "reports": len(state.reports()), "approvals": by_status, "audit": state.gateway.audit.summary(), "limitations": ["No OS-backed identity isolation is verified.", "Provider assessments are configuration-only."]}

    @app.get("/api/v1/overview/verification")
    def overview_verification(_identity: str = Depends(viewer)) -> dict[str, Any]:
        records = state.verifications()
        return {"latest": records[-1] if records else None, "count": len(records), "empty": not records}

    @app.get("/api/v1/overview/activity", response_model=Page)
    def overview_activity(limit: int = 25, offset: int = 0, _identity: str = Depends(viewer)) -> dict[str, Any]:
        return _page(state.gateway.audit.list_events(limit=500), limit, offset)

    @app.post("/api/v1/verifications")
    def create_verification(body: VerificationRequest, request: Request, _identity: str = Depends(reviewer)) -> dict[str, Any]:
        try:
            run = run_verification(load_builtin_profile(body.profile))
        except RequirementProfileError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        identifier = f"vrf_{uuid.uuid4().hex}"
        evidence = state.state_dir / "history" / f"{identifier}.json"
        write_json(run, evidence)
        report_path = None
        if body.report_format == "html":
            report_path = write_html(run, state.state_dir / "reports" / f"{identifier}.html")
        elif body.report_format == "markdown":
            report_path = write_markdown(run, state.state_dir / "reports" / f"{identifier}.md")
        report_id = None
        if report_path is not None:
            report_id = next((item["id"] for item in state.reports() if item["name"] == report_path.name), None)
        return {"id": identifier, "timestamp": run.timestamp, "profile": run.profile_name, "metrics": calculate_metrics(run.results), "evidence_id": identifier, "report_id": report_id, "request_id": request.state.request_id}

    @app.get("/api/v1/verifications", response_model=Page)
    def list_verifications(limit: int = 25, offset: int = 0, _identity: str = Depends(viewer)) -> dict[str, Any]:
        records = []
        for record in state.verifications():
            records.append({key: value for key, value in record.items() if key != "path"})
        return _page(records, limit, offset)

    @app.get("/api/v1/verifications/{verification_id}")
    def get_verification(verification_id: str, _identity: str = Depends(viewer)) -> dict[str, Any]:
        path = state.verification_path(verification_id)
        if path is None:
            raise HTTPException(status_code=404, detail="Verification not found.")
        return read_json(path)

    @app.get("/api/v1/verifications/{verification_id}/results")
    def verification_results(verification_id: str, _identity: str = Depends(viewer)) -> list[dict[str, Any]]:
        path = state.verification_path(verification_id)
        if path is None:
            raise HTTPException(status_code=404, detail="Verification not found.")
        return list(read_json(path)["results"])

    @app.get("/api/v1/verifications/{verification_id}/evidence")
    def verification_evidence(verification_id: str, _identity: str = Depends(viewer)) -> list[dict[str, Any]]:
        path = state.verification_path(verification_id)
        if path is None:
            raise HTTPException(status_code=404, detail="Verification not found.")
        return [{"check_id": item.get("check_id"), "evidence": item.get("evidence", {}), "method": item.get("verification_method"), "limitations": item.get("known_limitations")} for item in read_json(path)["results"]]

    @app.get("/api/v1/profiles")
    def profiles(_identity: str = Depends(viewer)) -> list[dict[str, Any]]:
        return [{"id": name, "description": load_builtin_profile(name).description, "version": load_builtin_profile(name).version} for name in list_builtin_profiles()]

    @app.get("/api/v1/profiles/{profile_id}")
    def profile(profile_id: str, _identity: str = Depends(viewer)) -> dict[str, Any]:
        try:
            item = load_builtin_profile(profile_id)
        except RequirementProfileError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"id": item.name, "version": item.version, "description": item.description, "requirements": [asdict(requirement) for requirement in item.requirements]}

    @app.get("/api/v1/policies")
    def policies(_identity: str = Depends(reviewer)) -> list[dict[str, Any]]:
        return [{"id": state.gateway.policy.version, "version": state.gateway.policy.version, "rule_ids": [rule.rule_id for rule in state.gateway.policy.rules]}]

    @app.get("/api/v1/policies/{policy_id}")
    def policy(policy_id: str, _identity: str = Depends(reviewer)) -> dict[str, Any]:
        if policy_id != state.gateway.policy.version:
            raise HTTPException(status_code=404, detail="Policy not found.")
        return {"id": policy_id, "version": policy_id, "rules": [{"id": rule.rule_id, "effect": rule.effect.value, "explanation": rule.explanation} for rule in state.gateway.policy.rules]}

    @app.get("/api/v1/policies/{policy_id}/versions")
    def policy_versions(policy_id: str, _identity: str = Depends(reviewer)) -> list[dict[str, str]]:
        if policy_id != state.gateway.policy.version:
            raise HTTPException(status_code=404, detail="Policy not found.")
        return [{"version": policy_id, "status": "current"}]

    @app.get("/api/v1/approvals", response_model=Page)
    def approvals(limit: int = 25, offset: int = 0, status: str | None = None, _identity: str = Depends(reviewer)) -> dict[str, Any]:
        rows = state.gateway.list_approvals()
        if status:
            rows = [item for item in rows if item["status"] == status]
        return _page(rows, limit, offset)

    @app.get("/api/v1/approvals/{approval_id}")
    def approval(approval_id: str, _identity: str = Depends(reviewer)) -> dict[str, Any]:
        row = state.gateway.approvals.get(approval_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Approval not found.")
        return {"approval": row, "events": state.gateway.approvals.events(approval_id)}

    def approval_action(approval_id: str, body: ApprovalAction, request: Request, action: str, reviewer_identity: str) -> dict[str, Any]:
        if action == "approve":
            changed, projection = state.gateway.approve_approval(approval_id, reviewer_identity, request.state.request_id)
        elif action == "reject":
            changed, projection = state.gateway.reject_approval(approval_id, reviewer_identity, body.reason, request.state.request_id)
        else:
            changed, projection = state.gateway.revoke_approval(approval_id, reviewer_identity, body.reason, request.state.request_id)
        if state.gateway.approvals.get(approval_id) is None:
            raise HTTPException(status_code=404, detail="Approval not found.")
        return {"changed": changed, "approval_id": approval_id, "audit_projection": {"delivered": projection.delivered, "pending": projection.pending, "errors": list(projection.errors)}, "request_id": request.state.request_id}

    @app.post("/api/v1/approvals/{approval_id}/approve")
    def approve(approval_id: str, body: ApprovalAction, request: Request, reviewer_identity: str = Depends(reviewer)) -> dict[str, Any]:
        return approval_action(approval_id, body, request, "approve", reviewer_identity)

    @app.post("/api/v1/approvals/{approval_id}/reject")
    def reject(approval_id: str, body: ApprovalAction, request: Request, reviewer_identity: str = Depends(reviewer)) -> dict[str, Any]:
        return approval_action(approval_id, body, request, "reject", reviewer_identity)

    @app.post("/api/v1/approvals/{approval_id}/revoke")
    def revoke(approval_id: str, body: ApprovalAction, request: Request, reviewer_identity: str = Depends(reviewer)) -> dict[str, Any]:
        return approval_action(approval_id, body, request, "revoke", reviewer_identity)

    @app.get("/api/v1/audit", response_model=Page)
    def audit(limit: int = 50, offset: int = 0, approval_id: str | None = None, decision: str | None = None, tool_name: str | None = None, _identity: str = Depends(reviewer)) -> dict[str, Any]:
        # Fetch up to the documented API maximum then paginate consistently.
        events = state.gateway.audit.list_events(limit=500, approval_id=approval_id, decision=decision, tool_name=tool_name)
        return _page(events, limit, offset)

    @app.get("/api/v1/audit/summary")
    def audit_summary(_identity: str = Depends(reviewer)) -> dict[str, Any]:
        return state.gateway.audit.summary()

    @app.get("/api/v1/audit/integrity")
    def audit_integrity(_identity: str = Depends(reviewer)) -> dict[str, Any]:
        return {"chain_valid": state.gateway.audit.verify_chain(), "outbox_pending": len(state.gateway.approvals.pending_audit_events()), "limitation": "A local administrator can rewrite the database and chain; this is tamper-evident, not tamper-proof."}

    @app.get("/api/v1/integrations")
    def integrations(_identity: str = Depends(viewer)) -> list[dict[str, str]]:
        return registry_as_dicts()

    @app.get("/api/v1/integrations/{integration_id}")
    def integration(integration_id: str, _identity: str = Depends(viewer)) -> dict[str, str]:
        normalized = integration_id.lower().replace("-", " ")
        item = next((candidate for candidate in registry_as_dicts() if candidate["provider"].lower() == normalized), None)
        if item is None:
            raise HTTPException(status_code=404, detail="Integration not found.")
        return item

    @app.post("/api/v1/assessments")
    def assessment(body: AssessmentRequest, _identity: str = Depends(reviewer)) -> dict[str, Any]:
        suffix = {"claude-code": ".json", "codex": ".toml", "gemini-cli": ".json", "generic": ".json"}[body.provider]
        staging_parent = state.state_dir / "assessments"
        temporary_parent: tempfile.TemporaryDirectory[str] | None = None
        # Use a short standard-library temporary path only when Windows path
        # limits would prevent parsing explicitly supplied content. The file is
        # removed in all cases and is never used to discover host configuration.
        if len(str(staging_parent / f".staging-{uuid.uuid4().hex}{suffix}")) >= 220:
            temporary_parent = tempfile.TemporaryDirectory(prefix="your-warden-assess-")
            staging_parent = Path(temporary_parent.name)
        staging = staging_parent / f".staging-{uuid.uuid4().hex}{suffix}"
        try:
            staging.write_text(body.configuration_content, encoding="utf-8")
            inventory = assess_provider(body.provider, staging)
        except (OSError, ProviderAssessmentError) as exc:
            raise HTTPException(status_code=422, detail=f"Configuration assessment failed: {type(exc).__name__}.") from exc
        finally:
            try:
                staging.unlink(missing_ok=True)
            except OSError:
                pass
            if temporary_parent is not None:
                temporary_parent.cleanup()
        assessment_id = f"asm_{uuid.uuid4().hex}"
        payload = {"id": assessment_id, "timestamp": _utc_now(), "scope": "explicit supplied configuration declaration only", "runtime_guarantees": "RUNTIME_UNVERIFIED", "inventory": inventory.as_dict()}
        (state.state_dir / "assessments" / f"{assessment_id}.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload

    @app.get("/api/v1/assessments", response_model=Page)
    def assessments(limit: int = 25, offset: int = 0, _identity: str = Depends(viewer)) -> dict[str, Any]:
        return _page(state.assessments(), limit, offset)

    @app.get("/api/v1/isolation/status")
    def isolation_status(_identity: str = Depends(viewer)) -> dict[str, Any]:
        return {"process_isolation": "SUPPORTED_BY_PHASE7_DEMONSTRATION", "current_api_runtime_resource_service": "NOT_STARTED", "os_identity_isolation": "UNVERIFIED", "docker_runtime_isolation": "UNVERIFIED", "scope": "synthetic resources only"}

    @app.get("/api/v1/isolation/evidence")
    def isolation_evidence(_identity: str = Depends(viewer)) -> dict[str, Any]:
        return {"available": False, "reason": "The API has not started a process-isolation demonstration. Run `warden demo isolation` to generate synthetic evidence.", "limitations": ["Same Windows account in the existing local demonstration.", "Docker daemon was not available during Phase 7.5 implementation."]}

    @app.get("/api/v1/reports", response_model=Page)
    def reports(limit: int = 25, offset: int = 0, _identity: str = Depends(viewer)) -> dict[str, Any]:
        return _page(state.reports(), limit, offset)

    @app.get("/api/v1/reports/{report_id}")
    def report(report_id: str, _identity: str = Depends(viewer)) -> dict[str, Any]:
        path = state.report_path(report_id)
        if path is None:
            raise HTTPException(status_code=404, detail="Report not found.")
        return next(item for item in state.reports() if item["id"] == report_id)

    @app.get("/api/v1/reports/{report_id}/download")
    def report_download(report_id: str, _identity: str = Depends(viewer)):
        path = state.report_path(report_id)
        if path is None:
            raise HTTPException(status_code=404, detail="Report not found.")
        return FileResponse(path, filename=path.name, media_type="application/octet-stream")

    @app.get("/api/v1/history", response_model=Page)
    def history(limit: int = 25, offset: int = 0, _identity: str = Depends(viewer)) -> dict[str, Any]:
        records = [{key: value for key, value in record.items() if key != "path"} for record in state.verifications()]
        return _page(records, limit, offset)

    @app.get("/api/v1/comparisons")
    def comparisons(_identity: str = Depends(viewer)) -> list[dict[str, Any]]:
        return []  # There are no persisted comparison records until a caller creates two verification exports.

    # Legacy local API routes remain for Phase 2 consumers. They delegate to the
    # same gateway and do not expose broader capabilities.
    @app.get("/health")
    def legacy_health() -> dict[str, Any]:
        return health()

    @app.post("/tools/request")
    def legacy_tool_request(body: ToolRequestBody, x_warden_client_key: str | None = Header(default=None)) -> dict[str, Any]:
        try:
            session = state.identities.authenticate(x_warden_client_key, body.session_id)
        except IdentityError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        from .models import ToolRequest
        return asdict(state.gateway.handle(session, ToolRequest(body.tool_name, body.arguments, body.approval_id)))

    return app

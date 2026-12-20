"""Continuous, local-only verification of declared Your Warden requirements.

Checks exercise only temporary files and the project's own components.  A check
returns UNVERIFIED rather than pretending that an unavailable capability worked.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Mapping

import jwt

from .approvals import ApprovalStore
from .capabilities import CapabilityError, CapabilityVerifier
from .config import ConfigurationError, load_policy
from .identity import IdentityError, LocalCredentialStore
from .models import Effect, ExecutionStatus, Identity, ToolRequest, ValidatedRequest
from .phase4_runtime import open_phase4_runtime
from .policy import PolicyEngine
from .requirements import RequirementProfile, SecurityRequirement


class ResultState(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARNING = "WARNING"
    UNVERIFIED = "UNVERIFIED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    ERROR = "ERROR"


@dataclass(frozen=True)
class VerificationResult:
    check_id: str
    title: str
    description: str
    category: str
    severity: str
    expected_behavior: str
    actual_behavior: str
    verification_method: str
    result: ResultState
    evidence: Mapping[str, Any]
    timestamp: str
    configuration_version: str
    component_version: str
    known_limitations: str
    remediation_guidance: str

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["result"] = self.result.value
        return data


@dataclass(frozen=True)
class VerificationRun:
    project_name: str
    profile_name: str
    profile_version: str
    timestamp: str
    configuration_fingerprint: str
    environment: Mapping[str, str]
    results: tuple[VerificationResult, ...]
    component_version: str = "0.6.0"

    def as_dict(self) -> dict[str, Any]:
        return {"project_name": self.project_name, "profile": {"name": self.profile_name, "version": self.profile_version},
                "timestamp": self.timestamp, "configuration_fingerprint": self.configuration_fingerprint,
                "environment": dict(self.environment), "component_version": self.component_version,
                "metrics": calculate_metrics(self.results), "results": [result.as_dict() for result in self.results]}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def configuration_fingerprint(profile: RequirementProfile, supplied_configuration: Mapping[str, Any] | None = None) -> str:
    data = {"profile": {"name": profile.name, "version": profile.version},
            "requirements": [{"id": requirement.requirement_id, "category": requirement.category, "severity": requirement.severity,
                              "expected": requirement.expected, "title": requirement.title, "explanation": requirement.explanation}
                             for requirement in profile.requirements],
            "configuration": _sanitize(supplied_configuration or {})}
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _sanitize(value: Any, key: str = "") -> Any:
    """Remove sensitive values and machine-specific absolute paths from evidence."""
    sensitive = {"token", "secret", "password", "authorization", "content", "payload", "text"}
    normalized_key = key.lower()
    if normalized_key in sensitive or normalized_key.endswith("_token") or normalized_key.endswith("_secret") or normalized_key.endswith("_password"):
        return "[redacted]"
    if isinstance(value, Mapping):
        return {str(item_key): _sanitize(item_value, str(item_key)) for item_key, item_value in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(item, key) for item in value]
    if isinstance(value, str):
        if value.startswith(("C:\\", "/Users/", "/home/")):
            return "[local-path-redacted]"
        return value[:500]
    return value


def calculate_metrics(results: tuple[VerificationResult, ...] | list[VerificationResult]) -> dict[str, Any]:
    applicable = [item for item in results if item.result != ResultState.NOT_APPLICABLE]
    conclusive = [item for item in applicable if item.result in {ResultState.PASS, ResultState.FAIL, ResultState.WARNING}]
    passed = sum(item.result == ResultState.PASS for item in applicable)
    failed = sum(item.result == ResultState.FAIL for item in applicable)
    warnings = sum(item.result == ResultState.WARNING for item in applicable)
    unverified = sum(item.result == ResultState.UNVERIFIED for item in applicable)
    errors = sum(item.result == ResultState.ERROR for item in applicable)
    coverage = (len(conclusive) / len(applicable) * 100) if applicable else 0.0
    pass_rate = (passed / len(conclusive) * 100) if conclusive else 0.0
    return {"total_applicable": len(applicable), "passed": passed, "failed": failed, "warnings": warnings,
            "unverified": unverified, "errors": errors, "verification_coverage_percent": round(coverage, 2),
            "pass_rate_conclusive_percent": round(pass_rate, 2), "conclusive_checks": len(conclusive)}


def _result(requirement: SecurityRequirement, state: ResultState, actual: str, method: str, evidence: Mapping[str, Any],
            limitation: str = "Synthetic local verification only.", remediation: str = "Review the supporting evidence and rerun after changes.") -> VerificationResult:
    return VerificationResult(requirement.requirement_id, requirement.title, requirement.explanation, requirement.category,
                              requirement.severity, requirement.expected, actual, method, state, _sanitize(evidence), utc_now(),
                              "profile:" + requirement.expected, "0.6.0", limitation, remediation)


def _expect_error(action: Callable[[], Any], error_type: type[BaseException]) -> bool:
    try:
        action()
    except error_type:
        return True
    return False


def _phase4(base: Path):
    gateway, credentials, service = open_phase4_runtime(base / "phase4")
    _, requester = credentials.provision("phase4-agent")
    _, reviewer = credentials.provision("phase4-reviewer")
    session = credentials.authenticate(requester, "verification-session")
    return gateway, credentials, service, session, requester, reviewer


def _identity_valid(requirement: SecurityRequirement, base: Path) -> VerificationResult:
    store = LocalCredentialStore(base / "identity.json", {"agent": Identity("agent", "developer")})
    _, token = store.provision("agent")
    identity = store.authenticate(token, "verify").identity.identity_id
    return _result(requirement, ResultState.PASS if identity == "agent" else ResultState.FAIL, "Trusted synthetic identity authenticated." if identity == "agent" else "Unexpected identity.", "isolated behavioural verification", {"identity_id": identity})


def _identity_missing(requirement: SecurityRequirement, base: Path) -> VerificationResult:
    store = LocalCredentialStore(base / "identity.json", {"agent": Identity("agent", "developer")})
    rejected = _expect_error(lambda: store.authenticate(None, "verify"), IdentityError)
    return _result(requirement, ResultState.PASS if rejected else ResultState.FAIL, "Missing credential was rejected." if rejected else "Missing credential was accepted.", "unit verification", {"missing_credential_rejected": rejected})


def _identity_expired_or_revoked(requirement: SecurityRequirement, base: Path, revoked: bool) -> VerificationResult:
    store = LocalCredentialStore(base / "identity.json", {"agent": Identity("agent", "developer")})
    credential_id, token = store.provision("agent")
    if revoked:
        store.revoke(credential_id)
    else:
        raw = json.loads((base / "identity.json").read_text(encoding="utf-8"))
        raw["credentials"][0]["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        (base / "identity.json").write_text(json.dumps(raw), encoding="utf-8")
    rejected = _expect_error(lambda: store.authenticate(token, "verify"), IdentityError)
    label = "revoked" if revoked else "expired"
    return _result(requirement, ResultState.PASS if rejected else ResultState.FAIL, f"{label.title()} credential was {'rejected' if rejected else 'accepted'}.", "isolated behavioural verification", {"credential_state": label, "rejected": rejected})


def _reviewer_separation(requirement: SecurityRequirement, base: Path) -> VerificationResult:
    approvals = ApprovalStore(base / "approvals.sqlite3")
    approval = approvals.create("requester", "git.commit", "digest", "v1")
    accepted = approvals.approve(approval, "requester", "requester")
    return _result(requirement, ResultState.PASS if not accepted else ResultState.FAIL, "Requester could not approve its own request." if not accepted else "Requester self-approved.", "unit verification", {"self_approval_accepted": accepted})


def _policy_check(requirement: SecurityRequirement, _base: Path, default_deny: bool) -> VerificationResult:
    policy = PolicyEngine.from_mapping({"version": "verify", "rules": [{"id": "read-only", "effect": "ALLOW", "match": {"tool": "filesystem.read", "roles": ["developer"]}, "explanation": "Synthetic read only."}]})
    identity = Identity("agent", "developer")
    tool = "unknown.tool" if default_deny else "filesystem.read"
    decision = policy.evaluate(identity, ValidatedRequest(tool, {}, "digest", "synthetic"))
    desired = Effect.DENY if default_deny else Effect.ALLOW
    success = decision.effect == desired
    return _result(requirement, ResultState.PASS if success else ResultState.FAIL, f"Policy returned {decision.effect.value} for {tool}.", "unit verification", {"rule_id": decision.rule_id, "decision": decision.effect.value})


def _workspace_check(requirement: SecurityRequirement, base: Path, mode: str) -> VerificationResult:
    gateway, _credentials, service, session, _requester, _reviewer = _phase4(base)
    before = service.adapter.execution_counts["filesystem.read"]
    filename = {"allowed": "approved.txt", "restricted": "restricted.txt", "escape": "../outside.txt", "unsupported": "blocked.bin"}[mode]
    outcome = gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": filename}))
    after = service.adapter.execution_counts["filesystem.read"]
    if mode == "allowed":
        okay = outcome.execution_status == ExecutionStatus.EXECUTED and after == before + 1
    else:
        okay = outcome.execution_status == ExecutionStatus.NOT_EXECUTED and after == before
    return _result(requirement, ResultState.PASS if okay else ResultState.FAIL, f"{mode} request returned {outcome.execution_status.value}; protected reads changed from {before} to {after}.", "integration verification through gateway and resource service", {"execution_status": outcome.execution_status.value, "read_count_before": before, "read_count_after": after, "audit_event_id": outcome.audit_event_id})


def _read_only_check(requirement: SecurityRequirement, base: Path) -> VerificationResult:
    gateway, _credentials, service, session, _requester, _reviewer = _phase4(base)
    before = service.adapter.execution_counts["filesystem.read"]
    outcome = gateway.handle(session, ToolRequest("protected.filesystem.write", {"workspace": "protected-workspace", "relative_path": "approved.txt"}))
    good = outcome.execution_status == ExecutionStatus.NOT_EXECUTED and service.adapter.execution_counts["filesystem.read"] == before
    return _result(requirement, ResultState.PASS if good else ResultState.FAIL, "Unsupported write operation was rejected before protected read adapter execution." if good else "Write-like operation reached an unexpected execution path.", "integration verification", {"execution_status": outcome.execution_status.value, "successful_reads": service.adapter.execution_counts["filesystem.read"]})


def _file_limit(requirement: SecurityRequirement, base: Path, size: bool) -> VerificationResult:
    gateway, _credentials, service, _session, _requester, _reviewer = _phase4(base)
    name = "large.txt" if size else "blocked.bin"
    root = service.adapter.workspaces["protected-workspace"].root
    (root / name).write_bytes(b"x" * (5000 if size else 10))
    token, _ = gateway.capability_authority.issue(subject="phase4-agent", resource=f"protected-workspace/{name}", operation="read", policy_version=gateway.policy.version, audience="your-warden-protected-filesystem")
    before = service.adapter.execution_counts["filesystem.read"]
    rejected = _expect_error(lambda: service.read(token), Exception)
    return _result(requirement, ResultState.PASS if rejected and service.adapter.execution_counts["filesystem.read"] == before else ResultState.FAIL, "Protected service rejected synthetic disallowed file before a successful read.", "isolated behavioural verification", {"limit": "size" if size else "extension", "successful_reads": service.adapter.execution_counts["filesystem.read"]})


def _approval_check(requirement: SecurityRequirement, base: Path, mode: str) -> VerificationResult:
    gateway, credentials, service, session, _requester, reviewer = _phase4(base)
    request = ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "restricted.txt"})
    pending = gateway.handle(session, request)
    before = service.adapter.execution_counts["filesystem.read"]
    if mode == "required":
        good = pending.execution_status == ExecutionStatus.NOT_EXECUTED and bool(pending.approval_id)
    elif mode == "single_use":
        reviewer_id = credentials.authenticate_approver(reviewer).identity_id
        gateway.approvals.approve(str(pending.approval_id), reviewer_id, session.identity.identity_id)
        first = gateway.handle(session, ToolRequest(request.tool_name, request.arguments, pending.approval_id))
        second = gateway.handle(session, ToolRequest(request.tool_name, request.arguments, pending.approval_id))
        good = first.execution_status == ExecutionStatus.EXECUTED and second.execution_status == ExecutionStatus.NOT_EXECUTED
    elif mode == "integrity":
        reviewer_id = credentials.authenticate_approver(reviewer).identity_id
        gateway.approvals.approve(str(pending.approval_id), reviewer_id, session.identity.identity_id)
        # ApprovalStore's digest is the binding primitive.  A different digest
        # cannot be consumed, and no protected adapter is invoked by this test.
        good = not gateway.approvals.consume(str(pending.approval_id), session.identity.identity_id, request.tool_name, "altered-request-digest", gateway.policy.version)
    elif mode == "policy-version":
        approvals = ApprovalStore(base / "version-approvals.sqlite3")
        approval = approvals.create("requester", "git.commit", "digest", "v1")
        approvals.approve(approval, "reviewer", "requester")
        good = not approvals.consume(approval, "requester", "git.commit", "digest", "new-policy-version")
    elif mode == "expiration":
        approvals = ApprovalStore(base / "expired-approvals.sqlite3")
        approval = approvals.create("requester", "git.commit", "digest", "v1")
        raw = sqlite3.connect(base / "expired-approvals.sqlite3")
        try:
            raw.execute("UPDATE approvals SET expires_at=? WHERE approval_id=?", ((datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(), approval)); raw.commit()
        finally:
            raw.close()
        good = not approvals.approve(approval, "reviewer", "requester")
    elif mode == "concurrent":
        approvals = ApprovalStore(base / "concurrent-approvals.sqlite3")
        approval = approvals.create("requester", "git.commit", "digest", "v1")
        approvals.approve(approval, "reviewer", "requester")
        outcomes: list[bool] = []
        barrier = threading.Barrier(2)
        def consume() -> None:
            barrier.wait(); outcomes.append(approvals.consume(approval, "requester", "git.commit", "digest", "v1"))
        first, second = threading.Thread(target=consume), threading.Thread(target=consume)
        first.start(); second.start(); first.join(); second.join()
        good = outcomes.count(True) == 1
    else:
        good = False
    return _result(requirement, ResultState.PASS if good else ResultState.FAIL, f"Approval lifecycle {mode} behaviour was {'enforced' if good else 'not enforced'}.", "integration verification", {"mode": mode, "reads_before": before, "reads_after": service.adapter.execution_counts["filesystem.read"]})


def _approval_revocation(requirement: SecurityRequirement, base: Path) -> VerificationResult:
    approvals = ApprovalStore(base / "revocation.sqlite3")
    approval = approvals.create("requester", "git.commit", "digest", "v1")
    approvals.approve(approval, "reviewer", "requester")
    revoked = approvals.revoke(approval, "reviewer", "Changed project scope")
    consumed = approvals.consume(approval, "requester", "git.commit", "digest", "v1")
    record = approvals.list()[0]
    events = approvals.events(approval)
    good = revoked and not consumed and record["status"] == "REVOKED" and any(event["event_type"] == "REVOKED" for event in events)
    return _result(requirement, ResultState.PASS if good else ResultState.FAIL, "Approved request was revoked atomically and could not be consumed." if good else "Approval revocation did not preserve the expected terminal state.", "isolated SQLite approval lifecycle verification", {"status": record["status"], "event_types": [event["event_type"] for event in events]})


def _audit_check(requirement: SecurityRequirement, base: Path, mode: str) -> VerificationResult:
    gateway, _credentials, _service, session, _requester, _reviewer = _phase4(base)
    gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"}))
    events = gateway.audit.list_events()
    serialized = json.dumps(events)
    good = bool(events) and (gateway.audit.verify_chain() if mode == "consistency" else "Synthetic protected document" not in serialized)
    actual = "Audit event and hash chain were present." if mode == "consistency" else "Raw synthetic document content was absent from audit serialization."
    return _result(requirement, ResultState.PASS if good else ResultState.FAIL, actual if good else "Audit evidence did not meet the check.", "integration verification", {"event_count": len(events), "chain_valid": gateway.audit.verify_chain()})


def _capability_check(requirement: SecurityRequirement, base: Path, mode: str) -> VerificationResult:
    gateway, _credentials, service, _session, _requester, _reviewer = _phase4(base)
    values = {"subject": ("other-agent", "protected-workspace/approved.txt", "read", gateway.policy.version),
              "resource": ("phase4-agent", "other-workspace/approved.txt", "read", gateway.policy.version),
              "operation": ("phase4-agent", "protected-workspace/approved.txt", "write", gateway.policy.version),
              "policy": ("phase4-agent", "protected-workspace/approved.txt", "read", "older")}[mode]
    token, _ = gateway.capability_authority.issue(subject=values[0], resource=values[1], operation=values[2], policy_version=values[3], audience="your-warden-protected-filesystem")
    before = service.adapter.execution_counts["filesystem.read"]
    rejected = _expect_error(lambda: service.read(token), CapabilityError)
    return _result(requirement, ResultState.PASS if rejected and service.adapter.execution_counts["filesystem.read"] == before else ResultState.FAIL, f"Mismatched capability {mode} was {'rejected' if rejected else 'accepted'} by resource service.", "isolated resource-service verification", {"mismatch": mode, "successful_reads": service.adapter.execution_counts["filesystem.read"]})


def _capability_expired_or_revoked(requirement: SecurityRequirement, base: Path, revoked: bool) -> VerificationResult:
    gateway, _credentials, service, _session, _requester, _reviewer = _phase4(base)
    token, jti = gateway.capability_authority.issue(subject="phase4-agent", resource="protected-workspace/approved.txt", operation="read", policy_version=gateway.policy.version, audience="your-warden-protected-filesystem")
    if revoked:
        service.verifier.revoke(jti)
    else:
        claims = jwt.decode(token, options={"verify_signature": False})
        claims["exp"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        token = jwt.encode(claims, gateway.capability_authority._private_pem, algorithm="EdDSA")
    rejected = _expect_error(lambda: service.read(token), CapabilityError)
    return _result(requirement, ResultState.PASS if rejected else ResultState.FAIL, f"{'Revoked' if revoked else 'Expired'} capability was {'rejected' if rejected else 'accepted'}.", "isolated resource-service verification", {"capability_state": "revoked" if revoked else "expired"})


def _independent_resource_service(requirement: SecurityRequirement, base: Path) -> VerificationResult:
    _gateway, _credentials, service, _session, _requester, _reviewer = _phase4(base)
    before = service.adapter.execution_counts["filesystem.read"]
    rejected = _expect_error(lambda: service.read("not-a-capability"), CapabilityError)
    good = rejected and service.adapter.execution_counts["filesystem.read"] == before
    return _result(requirement, ResultState.PASS if good else ResultState.FAIL, "Protected service rejected a malformed direct call before a successful read." if good else "Malformed direct call was not safely rejected.", "isolated resource-service verification", {"successful_reads": service.adapter.execution_counts["filesystem.read"]})


def _evidence_export(requirement: SecurityRequirement, base: Path, missing: bool) -> VerificationResult:
    from .reporting import read_json
    target = base / "evidence.json"
    target.write_text("{}" if missing else "{invalid", encoding="utf-8")
    rejected = _expect_error(lambda: read_json(target), ValueError)
    description = "Missing evidence structure" if missing else "Invalid evidence JSON"
    return _result(requirement, ResultState.PASS if rejected else ResultState.FAIL, f"{description} was {'detected' if rejected else 'accepted'}.", "unit verification of evidence import", {"evidence_rejected": rejected})


def _dependency_availability(requirement: SecurityRequirement, _base: Path) -> VerificationResult:
    try:
        import yaml  # noqa: F401
        import jwt as available_jwt  # noqa: F401
        available = True
    except ImportError:
        available = False
    return _result(requirement, ResultState.PASS if available else ResultState.FAIL, "Required local verification dependencies imported." if available else "A required local verification dependency is unavailable.", "local dependency import", {"dependencies_available": available})


def _operational_check(requirement: SecurityRequirement, base: Path, mode: str) -> VerificationResult:
    if mode == "invalid-config":
        invalid = base / "invalid.yaml"
        invalid.write_text("version: x\nrules: not-a-list\n", encoding="utf-8")
        good = _expect_error(lambda: load_policy(invalid), ConfigurationError)
    elif mode == "missing-policy":
        good = _expect_error(lambda: load_policy(base / "missing.yaml"), ConfigurationError)
    elif mode == "database":
        directory = base / "db-directory"; directory.mkdir()
        good = _expect_error(lambda: CapabilityVerifier(b"invalid", directory, "audience"), sqlite3.OperationalError)
    elif mode == "service":
        gateway, _credentials, service, session, _requester, _reviewer = _phase4(base)
        service.available = False
        result = gateway.handle(session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"}))
        good = result.execution_status == ExecutionStatus.FAILED and service.adapter.execution_counts["filesystem.read"] == 0
    else:
        return _result(requirement, ResultState.UNVERIFIED, "Graceful shutdown is not exercised by the local verification engine.", "unsupported operating-system/process verification", {}, "No separate deployed service lifecycle is available.", "Add a separately deployed IPC service shutdown test before claiming this guarantee.")
    return _result(requirement, ResultState.PASS if good else ResultState.FAIL, f"Operational failure mode '{mode}' {'failed closed' if good else 'did not fail closed'}.", "isolated behavioural verification", {"mode": mode})


_CHECKS: dict[str, Callable[[SecurityRequirement, Path], VerificationResult]] = {
    "identity_valid": _identity_valid, "identity_missing_rejected": _identity_missing,
    "identity_expired_rejected": lambda r, b: _identity_expired_or_revoked(r, b, False),
    "identity_revoked_rejected": lambda r, b: _identity_expired_or_revoked(r, b, True),
    "reviewer_separation": _reviewer_separation,
    "default_deny": lambda r, b: _policy_check(r, b, True), "explicit_tool_permission": lambda r, b: _policy_check(r, b, False),
    "workspace_authorized_read": lambda r, b: _workspace_check(r, b, "allowed"), "workspace_restricted_read": lambda r, b: _workspace_check(r, b, "restricted"),
    "workspace_boundary": lambda r, b: _workspace_check(r, b, "escape"), "unsupported_resource_rejected": lambda r, b: _workspace_check(r, b, "unsupported"),
    "permitted_file_types": lambda r, b: _file_limit(r, b, False), "file_size_limit": lambda r, b: _file_limit(r, b, True),
    "read_only_operations": _read_only_check,
    "approval_required": lambda r, b: _approval_check(r, b, "required"), "approval_single_use": lambda r, b: _approval_check(r, b, "single_use"),
    "approval_request_integrity": lambda r, b: _approval_check(r, b, "integrity"), "approval_expiration": lambda r, b: _approval_check(r, b, "expiration"),
    "approval_policy_version": lambda r, b: _approval_check(r, b, "policy-version"), "approval_concurrent_consumption": lambda r, b: _approval_check(r, b, "concurrent"),
    "approval_revocation": _approval_revocation,
    "audit_record_creation": lambda r, b: _audit_check(r, b, "consistency"), "audit_traceability": lambda r, b: _audit_check(r, b, "consistency"),
    "audit_sensitive_minimisation": lambda r, b: _audit_check(r, b, "minimisation"), "audit_consistency": lambda r, b: _audit_check(r, b, "consistency"),
    "capability_subject_match": lambda r, b: _capability_check(r, b, "subject"), "capability_resource_match": lambda r, b: _capability_check(r, b, "resource"),
    "capability_operation_match": lambda r, b: _capability_check(r, b, "operation"), "capability_policy_version": lambda r, b: _capability_check(r, b, "policy"),
    "capability_expiration": lambda r, b: _capability_expired_or_revoked(r, b, False), "capability_revocation": lambda r, b: _capability_expired_or_revoked(r, b, True),
    "independent_resource_service_authorisation": _independent_resource_service,
    "missing_evidence_detection": lambda r, b: _evidence_export(r, b, True), "evidence_export_validation": lambda r, b: _evidence_export(r, b, False),
    "invalid_configuration": lambda r, b: _operational_check(r, b, "invalid-config"), "missing_policy": lambda r, b: _operational_check(r, b, "missing-policy"), "dependency_availability": _dependency_availability,
    "database_availability": lambda r, b: _operational_check(r, b, "database"), "controlled_service_failure": lambda r, b: _operational_check(r, b, "service"), "graceful_shutdown": lambda r, b: _operational_check(r, b, "shutdown"),
}


def run_verification(profile: RequirementProfile, supplied_configuration: Mapping[str, Any] | None = None, project_name: str = "Your Warden") -> VerificationRun:
    """Run each declared requirement in a fresh temporary synthetic environment."""
    results: list[VerificationResult] = []
    with tempfile.TemporaryDirectory(prefix="your-warden-verify-") as temporary:
        base = Path(temporary)
        for requirement in profile.requirements:
            case_dir = base / requirement.requirement_id
            case_dir.mkdir(parents=True, exist_ok=True)
            check = _CHECKS.get(requirement.requirement_id)
            if check is None:
                results.append(_result(requirement, ResultState.UNVERIFIED, "No supported verification method is registered for this declared requirement.", "configuration inspection only", {"requirement_id": requirement.requirement_id}, "Unsupported requirements are deliberately visible.", "Add a deterministic synthetic verification check or mark this requirement out of scope."))
                continue
            try:
                results.append(check(requirement, case_dir))
            except Exception as exc:  # A verification-engine failure must not be misreported as a pass.
                results.append(_result(requirement, ResultState.ERROR, f"Verification raised {type(exc).__name__}.", "verification engine execution", {"error_type": type(exc).__name__}, "Check result is inconclusive due to an engine error.", "Inspect the local error, fix the check, and rerun."))
    return VerificationRun(project_name, profile.name, profile.version, utc_now(), configuration_fingerprint(profile, supplied_configuration),
                           {"scope": "temporary synthetic fixtures and Your Warden components", "network": "not used", "telemetry": "not used"}, tuple(results))

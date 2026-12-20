"""The one central authorization workflow. Adapters are reachable only here."""

from __future__ import annotations

import uuid
from typing import Any, Mapping

from .adapters import MockAdapters
from .approval_audit import ApprovalAuditProjector, ProjectionResult
from .approvals import ApprovalStore
from .audit import AuditStore, AuditStoreError
from .models import Effect, ExecutionStatus, GatewayResult, ToolRequest, TrustedSession
from .policy import PolicyEngine
from .validation import RequestValidationError, validate_request


class EnforcementGateway:
    """Separate deterministic authorization from execution.

    A pre-execution audit intent is written before calling a protected adapter.
    The final execution record cannot be atomically coupled to an arbitrary
    adapter, so a post-execution audit outage is returned as ``FAILED`` while
    retaining the intent record. This limitation is documented rather than
    hidden as a successful audit.
    """

    def __init__(
        self, policy: PolicyEngine, approvals: ApprovalStore, audit: AuditStore, adapters: MockAdapters,
        capability_authority=None, capability_audience: str = "your-warden-protected-filesystem",
    ):
        self.policy, self.approvals, self.audit, self.adapters = policy, approvals, audit, adapters
        self.capability_authority, self.capability_audience = capability_authority, capability_audience
        self.approval_audit = ApprovalAuditProjector(approvals, audit)

    def replace_policy(self, policy: PolicyEngine) -> None:
        """Administrative replacement; approvals under another version stop matching."""
        self.policy = policy

    def reconcile_approval_audit(self) -> ProjectionResult:
        """Retry any durable lifecycle events that were not yet hash-chain projected."""
        return self.approval_audit.sync()

    def list_approvals(self) -> list[dict[str, Any]]:
        rows = self.approvals.list()  # listing can record expiry transitions
        self.reconcile_approval_audit()
        return rows

    def approve_approval(self, approval_id: str, reviewer_identity_id: str, correlation_id: str) -> tuple[bool, ProjectionResult]:
        row = self.approvals.get(approval_id)
        if row is None:
            return False, self.reconcile_approval_audit()
        success = self.approvals.approve(approval_id, reviewer_identity_id, str(row["requester_identity_id"]), correlation_id)
        return success, self.reconcile_approval_audit()

    def reject_approval(self, approval_id: str, reviewer_identity_id: str, reason: str, correlation_id: str) -> tuple[bool, ProjectionResult]:
        success = self.approvals.reject(approval_id, reviewer_identity_id, reason, correlation_id)
        return success, self.reconcile_approval_audit()

    def revoke_approval(self, approval_id: str, reviewer_identity_id: str, reason: str, correlation_id: str) -> tuple[bool, ProjectionResult]:
        success = self.approvals.revoke(approval_id, reviewer_identity_id, reason, correlation_id)
        return success, self.reconcile_approval_audit()

    def _record(self, **kwargs: Any) -> str | None:
        try:
            return self.audit.record(**kwargs)
        except AuditStoreError:
            return None

    def _audit_unavailable(self, request_id: str, session: TrustedSession, tool_name: str, approval_id: str | None) -> GatewayResult:
        decision = self._decision(Effect.DENY, "audit-unavailable-deny", "Audit storage is unavailable; the protected adapter was not executed.")
        return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, decision.explanation, "audit-unavailable", approval_id)

    def handle(self, session: TrustedSession, request: ToolRequest) -> GatewayResult:
        request_id = f"req_{uuid.uuid4().hex}"
        try:
            validated = validate_request(session.identity, request)
        except RequestValidationError as exc:
            event = self._record(
                session_id=session.session_id, identity_id=session.identity.identity_id, tool_name=request.tool_name,
                decision=Effect.DENY.value, rule_id="validation-deny", explanation=str(exc), approval_id=request.approval_id,
                execution_status=ExecutionStatus.NOT_EXECUTED.value, request_digest="invalid",
                metadata={"request_id": request_id, "validation_failed": True}, correlation_id=request_id,
            )
            if event is None:
                return self._audit_unavailable(request_id, session, request.tool_name, request.approval_id)
            decision = self._decision(Effect.DENY, "validation-deny", str(exc))
            return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, str(exc), event)

        decision = self.policy.evaluate(session.identity, validated)
        if decision.effect == Effect.DENY:
            return self._not_executed(request_id, session, validated, decision, request.approval_id)

        if decision.effect == Effect.REQUIRE_APPROVAL:
            if not request.approval_id:
                approval_id = self.approvals.create(
                    session.identity.identity_id, validated.tool_name, validated.request_digest, self.policy.version,
                    correlation_id=request_id,
                )
                projection = self.reconcile_approval_audit()
                explanation = decision.explanation + " Approval is required before this protected action can run."
                if not projection.ok:
                    explanation += " Lifecycle audit delivery is pending because local audit storage is unavailable."
                event = self._record(
                    session_id=session.session_id, identity_id=session.identity.identity_id, tool_name=validated.tool_name,
                    decision=decision.effect.value, rule_id=decision.rule_id, explanation=explanation, approval_id=approval_id,
                    execution_status=ExecutionStatus.NOT_EXECUTED.value, request_digest=validated.request_digest,
                    metadata={"request_id": request_id, "approval_created": True, "audit_projection_pending": not projection.ok},
                    correlation_id=request_id,
                )
                return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, explanation, event or "audit-unavailable", approval_id)
            if not self.approvals.consume(
                request.approval_id, session.identity.identity_id, validated.tool_name, validated.request_digest,
                self.policy.version, request_id,
            ):
                denied = self._decision(Effect.DENY, "approval-deny", "Approval is missing, expired, altered, reused, or from an older policy version.")
                return self._not_executed(request_id, session, validated, denied, request.approval_id)
            # A consumed approval must be represented in the durable outbox and hash
            # chain before it can authorize an adapter call. Failure consumes the
            # approval but safely prevents execution; retry cannot replay it.
            projection = self.reconcile_approval_audit()
            if not projection.ok:
                return self._audit_unavailable(request_id, session, validated.tool_name, request.approval_id)

        execution_arguments: Mapping[str, Any] = validated.canonical_arguments
        if validated.tool_name == "protected.filesystem.read":
            if self.capability_authority is None:
                denied = self._decision(Effect.DENY, "capability-config-deny", "Protected resource capability authority is unavailable.")
                return self._not_executed(request_id, session, validated, denied, request.approval_id)
            try:
                token, _jti = self.capability_authority.issue(
                    subject=session.identity.identity_id, resource=str(validated.canonical_arguments["resource"]),
                    operation="read", policy_version=self.policy.version, audience=self.capability_audience,
                    ttl_seconds=60, single_use=True,
                )
            except Exception:
                denied = self._decision(Effect.DENY, "capability-issue-deny", "Protected resource capability could not be issued.")
                return self._not_executed(request_id, session, validated, denied, request.approval_id)
            execution_arguments = {**validated.canonical_arguments, "capability": token}

        # A successful durable intent is a prerequisite for every adapter call.
        intent = self._record(
            session_id=session.session_id, identity_id=session.identity.identity_id, tool_name=validated.tool_name,
            decision=decision.effect.value, rule_id=decision.rule_id,
            explanation="Authorization completed; execution intent recorded before adapter invocation.",
            approval_id=request.approval_id, execution_status="EXECUTION_PENDING", request_digest=validated.request_digest,
            metadata={"request_id": request_id, "summary": validated.summary, "record_type": "execution_intent"},
            correlation_id=request_id,
        )
        if intent is None:
            return self._audit_unavailable(request_id, session, validated.tool_name, request.approval_id)

        try:
            result = self.adapters.execute(validated.tool_name, execution_arguments)
            status, explanation = ExecutionStatus.EXECUTED, "Policy authorization completed; protected adapter executed."
        except Exception as exc:  # Adapter receives only canonical validated arguments.
            result, status, explanation = {"error": "adapter execution failed"}, ExecutionStatus.FAILED, f"Authorized adapter failed: {type(exc).__name__}."
        event = self._record(
            session_id=session.session_id, identity_id=session.identity.identity_id, tool_name=validated.tool_name,
            decision=decision.effect.value, rule_id=decision.rule_id, explanation=explanation, approval_id=request.approval_id,
            execution_status=status.value, request_digest=validated.request_digest,
            metadata={"request_id": request_id, "summary": validated.summary, "intent_event_id": intent}, correlation_id=request_id,
        )
        if event is None:
            # The intent is still hash-chain evidence that authorization was prepared.
            return GatewayResult(
                request_id, decision, ExecutionStatus.FAILED,
                "Adapter outcome could not be durably recorded after execution; inspect the execution-intent audit event.",
                intent, request.approval_id, result,
            )
        return GatewayResult(request_id, decision, status, explanation, event, request.approval_id, result)

    def _not_executed(self, request_id: str, session: TrustedSession, validated: Any, decision: Any, approval_id: str | None) -> GatewayResult:
        event = self._record(
            session_id=session.session_id, identity_id=session.identity.identity_id, tool_name=validated.tool_name,
            decision=decision.effect.value, rule_id=decision.rule_id, explanation=decision.explanation, approval_id=approval_id,
            execution_status=ExecutionStatus.NOT_EXECUTED.value, request_digest=validated.request_digest,
            metadata={"request_id": request_id, "summary": validated.summary}, correlation_id=request_id,
        )
        if event is None:
            return self._audit_unavailable(request_id, session, validated.tool_name, approval_id)
        return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, decision.explanation, event, approval_id)

    def _decision(self, effect: Effect, rule_id: str, explanation: str):
        from .models import PolicyDecision
        return PolicyDecision(effect, rule_id, explanation, self.policy.version)

"""The one central authorization workflow. Adapters are reachable only here."""

from __future__ import annotations

import uuid
from typing import Mapping, Any

from .adapters import MockAdapters
from .approvals import ApprovalStore
from .audit import AuditStore
from .models import Effect, ExecutionStatus, GatewayResult, ToolRequest, TrustedSession
from .policy import PolicyEngine
from .validation import RequestValidationError, validate_request


class EnforcementGateway:
    def __init__(self, policy: PolicyEngine, approvals: ApprovalStore, audit: AuditStore, adapters: MockAdapters,
                 capability_authority=None, capability_audience: str = "your-warden-protected-filesystem"):
        self.policy, self.approvals, self.audit, self.adapters = policy, approvals, audit, adapters
        self.capability_authority, self.capability_audience = capability_authority, capability_audience

    def replace_policy(self, policy: PolicyEngine) -> None:
        """Administrative operation; outstanding approvals stop matching the new version."""
        self.policy = policy

    def handle(self, session: TrustedSession, request: ToolRequest) -> GatewayResult:
        request_id = f"req_{uuid.uuid4().hex}"
        try:
            validated = validate_request(session.identity, request)
        except RequestValidationError as exc:
            event = self.audit.record(session_id=session.session_id, identity_id=session.identity.identity_id,
                                      tool_name=request.tool_name, decision=Effect.DENY.value, rule_id="validation-deny",
                                      explanation=str(exc), approval_id=request.approval_id,
                                      execution_status=ExecutionStatus.NOT_EXECUTED.value, request_digest="invalid",
                                      metadata={"validation_failed": True})
            decision = self._decision(Effect.DENY, "validation-deny", str(exc))
            return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, str(exc), event)

        decision = self.policy.evaluate(session.identity, validated)
        if decision.effect == Effect.DENY:
            return self._not_executed(request_id, session, validated, decision, request.approval_id)

        if decision.effect == Effect.REQUIRE_APPROVAL:
            if not request.approval_id:
                approval_id = self.approvals.create(session.identity.identity_id, validated.tool_name,
                                                    validated.request_digest, self.policy.version)
                explanation = decision.explanation + " Approval is required before this protected action can run."
                event = self.audit.record(session_id=session.session_id, identity_id=session.identity.identity_id,
                                          tool_name=validated.tool_name, decision=decision.effect.value, rule_id=decision.rule_id,
                                          explanation=explanation, approval_id=approval_id,
                                          execution_status=ExecutionStatus.NOT_EXECUTED.value, request_digest=validated.request_digest,
                                          metadata={"request_id": request_id, "approval_created": True})
                return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, explanation, event, approval_id)
            if not self.approvals.consume(request.approval_id, session.identity.identity_id, validated.tool_name,
                                          validated.request_digest, self.policy.version):
                denied = self._decision(Effect.DENY, "approval-deny", "Approval is missing, expired, altered, reused, or from an older policy version.")
                return self._not_executed(request_id, session, validated, denied, request.approval_id)

        # A capability is minted only after policy/approval success. The protected
        # service independently verifies it before any filesystem access.
        execution_arguments = validated.canonical_arguments
        if validated.tool_name == "protected.filesystem.read":
            if self.capability_authority is None:
                denied = self._decision(Effect.DENY, "capability-config-deny", "Protected resource capability authority is unavailable.")
                return self._not_executed(request_id, session, validated, denied, request.approval_id)
            try:
                token, _jti = self.capability_authority.issue(subject=session.identity.identity_id,
                    resource=str(validated.canonical_arguments["resource"]), operation="read", policy_version=self.policy.version,
                    audience=self.capability_audience, ttl_seconds=60, single_use=True)
            except Exception:
                denied = self._decision(Effect.DENY, "capability-issue-deny", "Protected resource capability could not be issued.")
                return self._not_executed(request_id, session, validated, denied, request.approval_id)
            execution_arguments = {**validated.canonical_arguments, "capability": token}

        # An adapter call happens only after an ALLOW decision or atomic approval consumption.
        try:
            result = self.adapters.execute(validated.tool_name, execution_arguments)
            status, explanation = ExecutionStatus.EXECUTED, "Policy authorization completed; protected adapter executed."
        except Exception as exc:  # Adapter receives no raw request beyond canonical validated arguments.
            result, status, explanation = {"error": "adapter execution failed"}, ExecutionStatus.FAILED, f"Authorized adapter failed: {type(exc).__name__}."
        event = self.audit.record(session_id=session.session_id, identity_id=session.identity.identity_id,
                                  tool_name=validated.tool_name, decision=decision.effect.value, rule_id=decision.rule_id,
                                  explanation=explanation, approval_id=request.approval_id,
                                  execution_status=status.value, request_digest=validated.request_digest,
                                  metadata={"request_id": request_id, "summary": validated.summary})
        return GatewayResult(request_id, decision, status, explanation, event, request.approval_id, result)

    def _not_executed(self, request_id: str, session: TrustedSession, validated, decision, approval_id: str | None) -> GatewayResult:
        event = self.audit.record(session_id=session.session_id, identity_id=session.identity.identity_id,
                                  tool_name=validated.tool_name, decision=decision.effect.value, rule_id=decision.rule_id,
                                  explanation=decision.explanation, approval_id=approval_id,
                                  execution_status=ExecutionStatus.NOT_EXECUTED.value, request_digest=validated.request_digest,
                                  metadata={"request_id": request_id, "summary": validated.summary})
        return GatewayResult(request_id, decision, ExecutionStatus.NOT_EXECUTED, decision.explanation, event, approval_id)

    def _decision(self, effect: Effect, rule_id: str, explanation: str):
        from .models import PolicyDecision
        return PolicyDecision(effect, rule_id, explanation, self.policy.version)

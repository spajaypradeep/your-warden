"""Reviewer demonstration: deterministic agent requests, independent service enforcement."""

from __future__ import annotations

import tempfile
from pathlib import Path

from warden_v2.capabilities import CapabilityError
from warden_v2.models import ToolRequest
from warden_v2.phase4_runtime import open_phase4_runtime


def read(name: str, approval_id: str | None = None) -> ToolRequest:
    return ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": name}, approval_id)


def show(label: str, result, service) -> None:
    print(f"\n{label}\n  decision={result.decision.effect.value} rule={result.decision.rule_id} execution={result.execution_status.value}\n  audit={result.audit_event_id} successful_resource_reads={service.adapter.execution_counts['filesystem.read']}")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="your-warden-phase4-") as temp:
        gateway, credentials, service = open_phase4_runtime(Path(temp))
        _agent_id, agent_token = credentials.provision("phase4-agent", 300)
        _reviewer_id, reviewer_token = credentials.provision("phase4-reviewer", 300)
        session = credentials.authenticate(agent_token, "deterministic-agent")
        reviewer = credentials.authenticate_approver(reviewer_token)

        permitted = gateway.handle(session, read("approved.txt")); show("1. Permitted resource access", permitted, service)
        rejected = gateway.handle(session, read("blocked.bin")); show("2. Rejected operation", rejected, service)
        pending = gateway.handle(session, read("restricted.txt")); show("3. Human approval requested", pending, service)
        gateway.approvals.approve(pending.approval_id, reviewer.identity_id, session.identity.identity_id)
        approved = gateway.handle(session, read("restricted.txt", pending.approval_id)); show("4. Human-approved operation", approved, service)

        # A capability minted directly for demonstration expires before the service sees it.
        expired_token, _ = gateway.capability_authority.issue(subject=session.identity.identity_id, resource="protected-workspace/approved.txt", operation="read", policy_version=gateway.policy.version, audience="your-warden-protected-filesystem", ttl_seconds=1)
        import time; time.sleep(1.1)
        try:
            service.read(expired_token)
        except CapabilityError:
            print("\n5. Expired authorisation: rejected by independent resource service")

        token, jti = gateway.capability_authority.issue(subject=session.identity.identity_id, resource="protected-workspace/approved.txt", operation="read", policy_version=gateway.policy.version, audience="your-warden-protected-filesystem")
        service.verifier.revoke(jti)
        try:
            service.read(token)
        except CapabilityError:
            print("6. Revoked authorisation: rejected by independent resource service")
        try:
            service.read("not-a-capability")
        except CapabilityError:
            print("7. Missing/forged authorisation: rejected by independent resource service")
        print("8. Gateway audit complete:", gateway.audit.verify_chain(), "document content stored:", "Synthetic protected document" in str(gateway.audit.list_events()))


if __name__ == "__main__":
    main()

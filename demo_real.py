"""Phase 3 local-only real filesystem demonstration using synthetic files only."""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

from warden_v2.identity import IdentityError
from warden_v2.models import ToolRequest
from warden_v2.real_runtime import open_real_runtime


def show(label: str, requested: str, result, gateway) -> None:
    print(f"\n{label}")
    print("  Requested operation:", requested)
    print("  Decision:", result.decision.effect.value)
    print("  Policy rule:", result.decision.rule_id)
    print("  Execution result:", result.execution_status.value)
    print("  Audit reference:", result.audit_event_id)
    print("  Real filesystem successful reads:", gateway.adapters.execution_counts["filesystem.read"])


def request(path: str, approval_id: str | None = None) -> ToolRequest:
    return ToolRequest("filesystem.read", {"workspace": "phase3-workspace", "relative_path": path}, approval_id)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="your-warden-real-demo-") as temp:
        gateway, credentials, _workspace = open_real_runtime(Path(temp))
        _agent_credential, agent_token = credentials.provision("phase3-agent", ttl_seconds=300)
        _reviewer_credential, reviewer_token = credentials.provision("phase3-reviewer", ttl_seconds=300)
        session = credentials.authenticate(agent_token, "real-demo-session")
        reviewer = credentials.authenticate_approver(reviewer_token)

        approved = gateway.handle(session, request("approved_document.txt"))
        show("1. Authorized client reads approved synthetic document", "filesystem.read approved_document.txt", approved, gateway)

        denied_type = gateway.handle(session, request("unsupported_document.bin"))
        show("2. Unauthorized unsupported document request is denied", "filesystem.read unsupported_document.bin", denied_type, gateway)

        denied_outside = gateway.handle(session, request("../outside.txt"))
        show("3. Request outside permitted workspace is denied", "filesystem.read ../outside.txt", denied_outside, gateway)

        restricted = gateway.handle(session, request("restricted_document.txt"))
        show("4. Restricted document requires approval", "filesystem.read restricted_document.txt", restricted, gateway)
        assert restricted.approval_id and gateway.approvals.approve(restricted.approval_id, reviewer.identity_id, session.identity.identity_id)
        consumed = gateway.handle(session, request("restricted_document.txt", restricted.approval_id))
        show("5. Approved restricted read succeeds exactly once", "filesystem.read restricted_document.txt + approval", consumed, gateway)

        expiring = gateway.handle(session, request("restricted_document.txt"))
        connection = sqlite3.connect(Path(temp) / "your_warden_phase3.sqlite3")
        try:
            connection.execute("UPDATE approvals SET expires_at='2000-01-01T00:00:00+00:00' WHERE approval_id=?", (expiring.approval_id,))
            connection.commit()
        finally:
            connection.close()
        expired = gateway.handle(session, request("restricted_document.txt", expiring.approval_id))
        show("6. Expired approval is rejected", "filesystem.read restricted_document.txt + expired approval", expired, gateway)

        for _ in range(3):
            prohibited = gateway.handle(session, request("unsupported_document.bin"))
        show("7. Multiple prohibited requests have no successful adapter execution", "filesystem.read unsupported_document.bin x3", prohibited, gateway)

        audit_text = str(gateway.audit.list_events())
        assert "Approved synthetic document" not in audit_text
        print("\n8. Audit contents minimized:", "PASS (document contents absent)")
        print("Audit chain valid:", gateway.audit.verify_chain())

        try:
            credentials.authenticate("invalid-credential", "bad-session")
        except IdentityError:
            print("Invalid identity handling: PASS (rejected before protected adapter)")


if __name__ == "__main__":
    main()

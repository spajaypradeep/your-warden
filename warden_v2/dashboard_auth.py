"""CLI-gated local dashboard authentication; no browser bootstrap privilege."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .audit import AuditStore
from .identity import IdentityError, LocalCredentialStore
from .models import Identity


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DashboardAuth:
    """Own dashboard credentials at a selected local state path.

    Bootstrap is deliberately CLI-only.  The browser can learn that setup is
    needed, but never creates an identity or obtains a privileged credential.
    """

    def __init__(self, state_dir: str | Path, audit: AuditStore):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.marker_path = self.state_dir / "dashboard_auth.json"
        self.audit = audit
        identities = {
            "dashboard-viewer": Identity("dashboard-viewer", "viewer", can_request=False, can_approve=False),
            "dashboard-reviewer": Identity("dashboard-reviewer", "reviewer", can_request=False, can_approve=True),
        }
        self.credentials = LocalCredentialStore(self.state_dir / "dashboard_credentials.json", identities)

    def configured(self) -> bool:
        return self.marker_path.is_file()

    def _write_marker(self, value: dict[str, Any]) -> None:
        temporary = self.marker_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
        try:
            os.chmod(temporary, 0o600)
        except OSError:
            pass
        os.replace(temporary, self.marker_path)

    def _audit(self, event: str, identity_id: str, credential_id: str | None = None) -> None:
        self.audit.record(session_id="local-cli-auth", identity_id=identity_id, tool_name=event,
                          decision="ALLOW", rule_id="local-auth-cli", explanation="Trusted local CLI authentication administration.",
                          approval_id=None, execution_status="NOT_EXECUTED",
                          request_digest=hashlib.sha256(f"{event}:{credential_id or ''}".encode()).hexdigest(),
                          metadata={"credential_id": credential_id} if credential_id else {})

    def setup(self, ttl_seconds: int) -> tuple[str, str]:
        if self.configured():
            raise IdentityError("Dashboard authentication is already initialized; bootstrap cannot be repeated.")
        credential_id, token = self.credentials.provision("dashboard-reviewer", ttl_seconds)
        self._write_marker({"schema_version": 1, "initialized_at": _now(), "initial_reviewer_credential_id": credential_id})
        self._audit("auth.setup", "dashboard-reviewer", credential_id)
        return credential_id, token

    def issue(self, role: str, reviewer_token: str, ttl_seconds: int) -> tuple[str, str]:
        if not self.configured():
            raise IdentityError("Dashboard authentication is not initialized. Run 'warden auth setup' locally first.")
        reviewer, _ = self.credentials.authenticate_with_credential(reviewer_token)
        if not reviewer.can_approve:
            raise IdentityError("A current reviewer credential is required to issue dashboard credentials.")
        identity_id = {"viewer": "dashboard-viewer", "reviewer": "dashboard-reviewer"}.get(role)
        if identity_id is None:
            raise IdentityError("Role must be viewer or reviewer.")
        credential_id, token = self.credentials.provision(identity_id, ttl_seconds)
        self._audit("auth.issue", reviewer.identity_id, credential_id)
        return credential_id, token

    def authenticate_viewer(self, token: str | None) -> tuple[Identity, str]:
        identity, credential_id = self.credentials.authenticate_with_credential(token)
        if identity.role not in {"viewer", "reviewer"}:
            raise IdentityError("Credential is not valid for the dashboard.")
        return identity, credential_id

    def authenticate_reviewer(self, token: str | None) -> tuple[Identity, str]:
        identity, credential_id = self.credentials.authenticate_with_credential(token)
        if not identity.can_approve:
            raise IdentityError("A reviewer credential is required.")
        return identity, credential_id

    def revoke(self, credential_id: str, reviewer_token: str) -> bool:
        reviewer, _ = self.authenticate_reviewer(reviewer_token)
        changed = self.credentials.revoke(credential_id)
        if changed:
            self._audit("auth.revoke", reviewer.identity_id, credential_id)
        return changed

    def status(self) -> dict[str, Any]:
        records = self.credentials.list_credentials()
        return {"configured": self.configured(), "active_credentials": sum(1 for item in records if not item["revoked"] and not item["expired"]),
                "credential_count": len(records)}

    def list_credentials(self, reviewer_token: str) -> list[dict[str, object]]:
        self.authenticate_reviewer(reviewer_token)
        return self.credentials.list_credentials()

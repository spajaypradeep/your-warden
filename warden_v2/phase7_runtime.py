"""Assembly for the separate child-process synthetic resource demonstration."""

from __future__ import annotations

from pathlib import Path

from .approvals import ApprovalStore
from .audit import AuditStore
from .capabilities import CapabilityAuthority
from .config import bundled_policy_path, load_policy
from .gateway import EnforcementGateway
from .identity import LocalCredentialStore
from .isolated_service import ProcessResourceService, ProcessResourceServiceAdapter
from .models import Identity


def open_phase7_runtime(base: Path):
    """Create only disposable synthetic state and return a started child service."""
    workspace = base / "resource-owned-workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "approved.txt").write_text("Synthetic Phase 7 protected document.\n", encoding="utf-8")
    identities = {
        "phase4-agent": Identity("phase4-agent", "student", workspaces={"protected-workspace": "resource-service-owned"}),
        "phase4-reviewer": Identity("phase4-reviewer", "reviewer", can_request=False, can_approve=True),
    }
    credentials = LocalCredentialStore(base / "credentials.json", identities)
    policy = load_policy(bundled_policy_path("phase4_protected_resource.yaml"))
    authority = CapabilityAuthority(base / "gateway-private.pem")
    service = ProcessResourceService(base / "resource-state", workspace, authority.public_key_pem, policy.version)
    service.start()
    gateway = EnforcementGateway(
        policy,
        ApprovalStore(base / "approvals.sqlite3"),
        AuditStore(base / "audit.sqlite3"),
        ProcessResourceServiceAdapter(service),
        capability_authority=authority,
    )
    return gateway, credentials, service

"""Phase 4 assembly: gateway does not receive the protected workspace root."""

from __future__ import annotations

from pathlib import Path

from .approvals import ApprovalStore
from .audit import AuditStore
from .capabilities import CapabilityAuthority, CapabilityVerifier
from .config import load_policy
from .gateway import EnforcementGateway
from .identity import LocalCredentialStore
from .models import Identity
from .resource_service import ProtectedFilesystemService, ResourceServiceAdapter


def open_phase4_runtime(base_dir: str | Path):
    base = Path(base_dir).resolve()
    # This root is passed only to the protected resource service construction.
    protected_workspace = base / "protected_service_workspace"
    protected_workspace.mkdir(parents=True, exist_ok=True)
    for name, content in {
        "approved.txt": "Synthetic protected document approved by Your Warden.\n",
        "restricted.txt": "Synthetic protected document requiring human approval.\n",
        "blocked.bin": "Unsupported synthetic protected file.\n",
    }.items():
        target = protected_workspace / name
        if not target.exists():
            target.write_text(content, encoding="utf-8")

    identities = {
        # The client/gateway identity has a label, never this filesystem path.
        "phase4-agent": Identity("phase4-agent", "student", workspaces={"protected-workspace": "resource-service-owned"}),
        "phase4-reviewer": Identity("phase4-reviewer", "reviewer", can_request=False, can_approve=True),
    }
    credentials = LocalCredentialStore(base / "phase4_credentials.json", identities)
    policy = load_policy(Path(__file__).resolve().parent.parent / "policies" / "phase4_protected_resource.yaml")
    authority = CapabilityAuthority(base / "gateway_capability_private.pem")
    verifier = CapabilityVerifier(authority.public_key_pem, base / "resource_service_capabilities.sqlite3", "your-warden-protected-filesystem")
    resource_service = ProtectedFilesystemService(workspace_label="protected-workspace", workspace_root=protected_workspace,
        verifier=verifier, policy_version=policy.version, allowed_subjects=frozenset({"phase4-agent"}))
    gateway = EnforcementGateway(policy, ApprovalStore(base / "gateway_approvals.sqlite3"), AuditStore(base / "gateway_audit.sqlite3"),
        ResourceServiceAdapter(resource_service), capability_authority=authority)
    return gateway, credentials, resource_service

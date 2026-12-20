"""Development-only assembly of synthetic identities, fixtures, policy, and stores."""

from __future__ import annotations

from pathlib import Path

from .adapters import MockAdapters
from .approvals import ApprovalStore
from .audit import AuditStore
from .config import load_policy
from .gateway import EnforcementGateway
from .identity import IdentityRegistry
from .models import Identity


def build_runtime(base_dir: str | Path, policy_name: str = "student_developer.yaml"):
    base = Path(base_dir).resolve()
    workspace = base / "synthetic_workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "permitted_note.txt").write_text("Synthetic project note. No real data.\n", encoding="utf-8")
    identities = {
        "agent-student": Identity("agent-student", "student", workspaces={"student-workspace": str(workspace)}),
        "agent-enterprise": Identity("agent-enterprise", "enterprise", workspaces={"enterprise-workspace": str(workspace)}),
        "agent-research": Identity("agent-research", "researcher", workspaces={"research-workspace": str(workspace)}),
        "reviewer-local": Identity("reviewer-local", "reviewer", can_request=False, can_approve=True),
    }
    registry = IdentityRegistry({"student-agent-key": "agent-student", "enterprise-agent-key": "agent-enterprise",
                                 "research-agent-key": "agent-research", "local-reviewer-key": "reviewer-local"}, identities)
    # Policies are immutable project configuration; base_dir is only local state
    # (SQLite and synthetic fixtures) and may be an empty temporary directory.
    project_root = Path(__file__).resolve().parent.parent
    policy = load_policy(project_root / "policies" / policy_name)
    database = base / "warden_v2.sqlite3"
    return EnforcementGateway(policy, ApprovalStore(database), AuditStore(database), MockAdapters()), registry

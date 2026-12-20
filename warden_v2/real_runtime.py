"""Assembly for the Phase 3 synthetic real-filesystem demonstration."""

from __future__ import annotations

from pathlib import Path

from .adapters import FilesystemWorkspace, RealFilesystemAdapter
from .approvals import ApprovalStore
from .audit import AuditStore
from .config import load_policy
from .gateway import EnforcementGateway
from .identity import LocalCredentialStore
from .models import Identity


def open_real_runtime(base_dir: str | Path):
    """Create only synthetic documents under base_dir; never discover user files."""
    base = Path(base_dir).resolve()
    workspace = base / "synthetic_workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    samples = {
        "approved_document.txt": "Approved synthetic document for Your Warden Phase 3.\n",
        "restricted_document.txt": "Restricted synthetic document requiring independent approval.\n",
        "empty_document.txt": "",
        "unsupported_document.bin": "Synthetic unsupported format.\n",
    }
    for name, content in samples.items():
        target = workspace / name
        if not target.exists():
            target.write_text(content, encoding="utf-8")
    identities = {
        "phase3-agent": Identity("phase3-agent", "student", workspaces={"phase3-workspace": str(workspace)}),
        "phase3-reviewer": Identity("phase3-reviewer", "reviewer", can_request=False, can_approve=True),
    }
    credentials = LocalCredentialStore(base / "local_credentials.json", identities)
    policy = load_policy(Path(__file__).resolve().parent.parent / "policies" / "real_filesystem_demo.yaml")
    adapter = RealFilesystemAdapter({"phase3-workspace": FilesystemWorkspace(workspace, frozenset({".txt", ".md"}), max_bytes=4096)})
    database = base / "your_warden_phase3.sqlite3"
    return EnforcementGateway(policy, ApprovalStore(database), AuditStore(database), adapter), credentials, workspace

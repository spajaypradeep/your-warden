"""Explicit local lifecycle controls for the synthetic Phase 7 resource service.

This is a demonstration service manager, not a Windows Service installer. It
never creates users, edits ACLs, touches the registry, or uses an administrator
token. The protected workspace contains generated synthetic text only.
"""

from __future__ import annotations

import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .capabilities import CapabilityAuthority
from .config import bundled_policy_path, load_policy
from .isolated_service import ProcessResourceService, ServiceUnavailable


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


class SyntheticServiceManager:
    """Start, observe and stop one explicitly requested synthetic child service."""

    def __init__(self, state_directory: str | Path):
        self.state_directory = Path(state_directory).resolve()
        self.root = self.state_directory / "resource-service"
        # Keep small control metadata in the selected state directory even when
        # a Windows path is too deep for a child-process workspace.
        self.metadata_path = self.state_directory / "resource-service.json"

    def _metadata(self) -> dict[str, Any] | None:
        try:
            raw = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            return raw if isinstance(raw, dict) else None
        except (OSError, json.JSONDecodeError):
            return None

    def _save(self, data: dict[str, Any]) -> None:
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata_path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")

    @staticmethod
    def _service_from(data: dict[str, Any]) -> ProcessResourceService:
        root = Path(str(data["root"]))
        workspace = Path(str(data["workspace"]))
        service = ProcessResourceService(root, workspace, (root / "service-public.pem").read_bytes(), str(data["policy_version"]))
        service.port = int(data["port"])
        service.token = (root / "service.token").read_text(encoding="utf-8").strip()
        return service

    def status(self) -> dict[str, Any]:
        data = self._metadata()
        if not data:
            return {"state": "NOT_CONFIGURED", "running": False, "scope": "synthetic only"}
        if data.get("state") == "STOPPED":
            return {**data, "running": False}
        try:
            service = self._service_from(data)
            code, payload = service._request("GET", "/health")
            ready = code == 200 and payload.get("status") == "ready"
        except (OSError, ServiceUnavailable, KeyError, ValueError):
            ready = False
        return {**data, "state": "RUNNING" if ready else "UNAVAILABLE", "running": ready}

    def start(self) -> dict[str, Any]:
        current = self.status()
        if current.get("running"):
            return current
        runtime_root = self.root
        # Windows still has path-dependent tool limits. A short, stdlib-created
        # temporary runtime root is safer than silently failing after setup.
        # This contains generated synthetic files only; the selected state dir
        # continues to hold durable control metadata.
        if len(str(runtime_root / "synthetic-protected-workspace")) >= 220:
            runtime_root = Path(tempfile.mkdtemp(prefix="your-warden-resource-"))
        runtime_root.mkdir(parents=True, exist_ok=True)
        workspace = runtime_root / "synthetic-protected-workspace"
        workspace.mkdir(parents=True, exist_ok=True)
        (workspace / "approved.txt").write_text("Synthetic managed resource-service document.\n", encoding="utf-8")
        policy = load_policy(bundled_policy_path("phase4_protected_resource.yaml"))
        authority = CapabilityAuthority(runtime_root / "gateway-private.pem")
        service = ProcessResourceService(runtime_root, workspace, authority.public_key_pem, policy.version)
        service.start()
        pid = service.process.pid if service.process is not None else None
        self._save({"state": "RUNNING", "root": str(runtime_root), "workspace": str(workspace), "port": service.port, "pid": pid, "policy_version": policy.version, "started_at": _timestamp(), "scope": "synthetic workspace only", "os_identity": "same user; unverified isolation", "temporary_runtime_root": runtime_root != self.root})
        return self.status()

    def stop(self) -> dict[str, Any]:
        data = self._metadata()
        if not data:
            return {"state": "NOT_CONFIGURED", "running": False, "scope": "synthetic only"}
        if data.get("state") == "STOPPED":
            return {**data, "running": False}
        try:
            service = self._service_from(data)
            service._request("POST", "/shutdown", {})
            deadline = time.monotonic() + 4.0
            while time.monotonic() < deadline:
                try:
                    service._request("GET", "/health", timeout=0.2)
                except ServiceUnavailable:
                    break
                time.sleep(0.05)
        except (OSError, ServiceUnavailable, KeyError, ValueError):
            # It may already be gone; report the observed state rather than raise.
            pass
        data["state"] = "STOPPED"
        data["stopped_at"] = _timestamp()
        self._save(data)
        return self.status()

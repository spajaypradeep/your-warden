"""Protected resource service: owns the Phase 4 synthetic workspace and verifies capabilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from .adapters import FilesystemWorkspace, RealFilesystemAdapter
from .capabilities import CapabilityError, CapabilityVerifier


class ResourceServiceError(RuntimeError):
    pass


class ProtectedFilesystemService:
    """A service boundary that never trusts gateway authorization alone."""

    def __init__(self, *, workspace_label: str, workspace_root: Path, verifier: CapabilityVerifier,
                 policy_version: str, audience: str = "your-warden-protected-filesystem", allowed_subjects: frozenset[str] = frozenset()):
        self.workspace_label, self.verifier, self.policy_version, self.audience = workspace_label, verifier, policy_version, audience
        self.allowed_subjects = allowed_subjects
        self.adapter = RealFilesystemAdapter({workspace_label: FilesystemWorkspace(workspace_root, frozenset({".txt", ".md"}), 4096)})
        self.available = True

    def read(self, capability: str) -> Mapping[str, Any]:
        if not self.available:
            raise ResourceServiceError("Protected resource service is unavailable.")
        claims = self.verifier.verify_and_consume(capability, self.policy_version)
        if self.allowed_subjects and claims["sub"] not in self.allowed_subjects:
            raise CapabilityError("Capability subject is not permitted by this protected service.")
        if claims["op"] != "read":
            raise CapabilityError("Capability does not permit filesystem read.")
        prefix = f"{self.workspace_label}/"
        resource = str(claims["res"])
        if not resource.startswith(prefix):
            raise CapabilityError("Capability resource is outside this protected service.")
        relative = resource[len(prefix):]
        supplied = Path(relative)
        if supplied.is_absolute() or ".." in supplied.parts:
            raise CapabilityError("Capability contains an unsafe resource path.")
        root = self.adapter.workspaces[self.workspace_label].root
        target = (root / supplied).resolve(strict=False)
        try:
            target.relative_to(root.resolve())
        except ValueError as exc:
            raise CapabilityError("Capability resource escapes protected workspace.") from exc
        return self.adapter.execute("filesystem.read", {"workspace": self.workspace_label, "path": str(target)})


class ResourceServiceAdapter:
    """Gateway-facing proxy; it has no workspace path or direct file operation."""

    def __init__(self, service: ProtectedFilesystemService):
        self.service = service

    @property
    def execution_counts(self) -> dict[str, int]:
        return self.service.adapter.execution_counts

    def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        if tool_name != "protected.filesystem.read" or not isinstance(arguments.get("capability"), str):
            raise ResourceServiceError("Protected service adapter requires a capability-bearing read request.")
        return self.service.read(str(arguments["capability"]))

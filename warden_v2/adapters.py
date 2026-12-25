"""Safe mock adapters: no network, no Git repository mutation, workspace-only reads."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


class AdapterError(RuntimeError):
    pass


@dataclass(frozen=True)
class FilesystemWorkspace:
    """Explicit local root and read constraints for a synthetic workspace."""
    root: Path
    allowed_extensions: frozenset[str]
    max_bytes: int = 65_536


class RealFilesystemAdapter:
    """Read-only adapter for an explicitly configured synthetic workspace.

    It rejects links/reparse points it can observe. On POSIX, O_NOFOLLOW plus
    fstat reduces path/open races. Windows Python lacks an equivalent openat
    primitive, so reparse validation is best effort and OS ACLs remain needed.
    """

    def __init__(self, workspaces: Mapping[str, FilesystemWorkspace]) -> None:
        self.workspaces = {name: FilesystemWorkspace(config.root.absolute(), config.allowed_extensions, config.max_bytes)
                           for name, config in workspaces.items()}
        self.execution_counts = {"filesystem.read": 0}

    @staticmethod
    def _is_reparse_or_link(path: Path) -> bool:
        try:
            details = os.lstat(path)
        except OSError as exc:
            raise AdapterError("File or path component is unavailable.") from exc
        if stat.S_ISLNK(details.st_mode):
            return True
        attributes = getattr(details, "st_file_attributes", 0)
        reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        return bool(attributes & reparse)

    def _verify_components(self, root: Path, target: Path) -> None:
        try:
            relative = target.relative_to(root)
        except ValueError as exc:
            raise AdapterError("Canonical path lies outside configured workspace.") from exc
        current = root
        if self._is_reparse_or_link(current):
            raise AdapterError("Configured workspace root cannot be a link or reparse point.")
        for component in relative.parts:
            current = current / component
            if self._is_reparse_or_link(current):
                raise AdapterError("Links and Windows reparse points are not permitted.")

    def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        if tool_name != "filesystem.read":
            raise AdapterError("Real adapter only exposes filesystem.read.")
        workspace_id = str(arguments.get("workspace", ""))
        config = self.workspaces.get(workspace_id)
        if not config:
            raise AdapterError("Workspace has no real filesystem adapter configuration.")
        # On Windows the child resource service can receive a short (8.3) form
        # for its configured root while a supplied absolute path resolves to a
        # long form. Check the configured spelling for a reparse point before
        # canonicalizing both sides, then compare canonical paths so one
        # physical directory is not treated as two unrelated workspaces.
        if self._is_reparse_or_link(config.root):
            raise AdapterError("Configured workspace root cannot be a link or reparse point.")
        root = config.root.resolve(strict=False)
        target = Path(str(arguments.get("path", ""))).resolve(strict=False)
        self._verify_components(root, target)
        if target.suffix.lower() not in config.allowed_extensions:
            raise AdapterError("File type is not permitted by adapter configuration.")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(target, flags)
        except OSError as exc:
            raise AdapterError("Cannot safely open requested file.") from exc
        try:
            details = os.fstat(descriptor)
            if not stat.S_ISREG(details.st_mode):
                raise AdapterError("Only regular files are permitted.")
            if details.st_size > config.max_bytes:
                raise AdapterError("File exceeds configured read size limit.")
            chunks: list[bytes] = []
            remaining = config.max_bytes + 1
            while remaining:
                block = os.read(descriptor, min(8192, remaining))
                if not block:
                    break
                chunks.append(block)
                remaining -= len(block)
            raw = b"".join(chunks)
            if len(raw) > config.max_bytes:
                raise AdapterError("File exceeds configured read size limit.")
        finally:
            os.close(descriptor)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise AdapterError("Only UTF-8 text sample documents are supported.") from exc
        self.execution_counts["filesystem.read"] += 1
        return {"read_only": True, "bytes": len(raw), "text": text}


class MockAdapters:
    def __init__(self) -> None:
        self.execution_counts = {"filesystem.read": 0, "http.post": 0, "git.commit": 0}
        self.http_receipts: list[dict[str, str]] = []
        self.git_receipts: list[dict[str, str]] = []

    def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        if tool_name not in self.execution_counts:
            raise AdapterError("No adapter is registered for this tool.")
        self.execution_counts[tool_name] += 1
        if tool_name == "filesystem.read":
            path = Path(str(arguments["path"]))
            if not path.is_file():
                raise AdapterError("Synthetic fixture file does not exist.")
            # Return only a bounded result in this demonstrator; never audit it.
            text = path.read_text(encoding="utf-8")
            return {"simulated": True, "bytes": len(text.encode("utf-8")), "text": text[:4096]}
        if tool_name == "http.post":
            receipt = {"destination": str(arguments["destination"]), "payload_sha256": str(arguments["payload_sha256"])}
            self.http_receipts.append(receipt)
            return {"simulated": True, "receipt": "mock-http-" + str(len(self.http_receipts))}
        receipt = {"repository": str(arguments["repository"]), "message_sha256": str(arguments["message_sha256"])}
        self.git_receipts.append(receipt)
        return {"simulated": True, "receipt": "mock-git-" + str(len(self.git_receipts))}

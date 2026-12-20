"""Schema validation, canonicalization, and request digests for the three mock tools."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse, urlunparse

from .models import Identity, ToolRequest, ValidatedRequest


class RequestValidationError(ValueError):
    pass


def _is_link_or_reparse(path: Path) -> bool:
    details = os.lstat(path)
    if stat.S_ISLNK(details.st_mode):
        return True
    attributes = getattr(details, "st_file_attributes", 0)
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _reject_link_components(root: Path, relative_path: str) -> None:
    """Reject observed links before resolve() can hide their original component."""
    supplied = Path(relative_path)
    if supplied.is_absolute() or ".." in supplied.parts:
        raise RequestValidationError("Absolute paths and parent traversal are not permitted.")
    try:
        if _is_link_or_reparse(root):
            raise RequestValidationError("Configured workspace root cannot be a link or reparse point.")
        current = root
        for part in supplied.parts:
            if part in ("", "."):
                continue
            current = current / part
            if current.exists() or current.is_symlink():
                if _is_link_or_reparse(current):
                    raise RequestValidationError("Links and Windows reparse points are not permitted.")
            else:
                break
    except OSError as exc:
        raise RequestValidationError("Unable to safely inspect requested path components.") from exc


def _digest(value: Mapping[str, Any]) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _workspace_path(identity: Identity, workspace_id: object, relative_path: object) -> tuple[str, str]:
    if not isinstance(workspace_id, str) or workspace_id not in identity.workspaces:
        raise RequestValidationError("Workspace is not assigned to this trusted identity.")
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise RequestValidationError("relative_path must be a non-empty string.")
    configured_root = Path(identity.workspaces[workspace_id]).absolute()
    _reject_link_components(configured_root, relative_path)
    root = configured_root.resolve(strict=False)
    candidate = (root / relative_path).resolve(strict=False)
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise RequestValidationError("Path escapes the assigned workspace boundary.") from exc
    return workspace_id, str(candidate)


def _normalise_destination(value: object) -> str:
    if not isinstance(value, str):
        raise RequestValidationError("destination must be a URL string.")
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password or parsed.fragment:
        raise RequestValidationError("destination must be an absolute HTTPS URL without credentials or fragment.")
    # The mock adapter never connects. Query values are retained in the digest
    # but are never written to audit logs.
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "/", "", parsed.query, ""))


def _protected_resource(identity: Identity, workspace_id: object, relative_path: object) -> Mapping[str, Any]:
    """Lexical validation for a root owned only by a separate resource service."""
    if not isinstance(workspace_id, str) or workspace_id not in identity.workspaces:
        raise RequestValidationError("Protected workspace is not assigned to this trusted identity.")
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise RequestValidationError("relative_path must be a non-empty string.")
    supplied = Path(relative_path)
    if supplied.is_absolute() or ".." in supplied.parts:
        raise RequestValidationError("Absolute paths and parent traversal are not permitted.")
    cleaned = Path(*[part for part in supplied.parts if part not in ("", ".")])
    if not cleaned.parts:
        raise RequestValidationError("A protected resource file path is required.")
    return {"workspace": workspace_id, "relative_path": cleaned.as_posix(), "file_name": cleaned.name,
            "extension": cleaned.suffix.lower(), "resource": f"{workspace_id}/{cleaned.as_posix()}"}


def validate_request(identity: Identity, request: ToolRequest) -> ValidatedRequest:
    """Validate known tool schemas; unknown tools fail closed."""
    args = request.arguments
    if not isinstance(args, Mapping):
        raise RequestValidationError("arguments must be an object.")

    if request.tool_name == "filesystem.read":
        workspace, path = _workspace_path(identity, args.get("workspace"), args.get("relative_path"))
        canonical: Mapping[str, Any] = {"workspace": workspace, "path": path, "file_name": Path(path).name, "extension": Path(path).suffix.lower()}
        summary = f"Read a file inside workspace '{workspace}'."
    elif request.tool_name == "protected.filesystem.read":
        canonical = _protected_resource(identity, args.get("workspace"), args.get("relative_path"))
        summary = f"Read protected resource '{canonical['file_name']}' through its owning service."
    elif request.tool_name == "http.post":
        destination = _normalise_destination(args.get("destination"))
        payload = args.get("payload")
        if not isinstance(payload, str) or len(payload) > 16_384:
            raise RequestValidationError("payload must be a string no larger than 16 KiB.")
        canonical = {"destination": destination, "payload_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(), "payload_size": len(payload)}
        summary = f"Simulate HTTPS POST to {urlparse(destination).netloc}."
    elif request.tool_name == "git.commit":
        workspace, repository = _workspace_path(identity, args.get("workspace"), args.get("relative_path", "."))
        message = args.get("message")
        if not isinstance(message, str) or not message.strip() or len(message) > 200:
            raise RequestValidationError("message must be a non-empty string no longer than 200 characters.")
        canonical = {"workspace": workspace, "repository": repository, "message_sha256": hashlib.sha256(message.encode("utf-8")).hexdigest()}
        summary = f"Simulate a Git commit in workspace '{workspace}'."
    else:
        raise RequestValidationError(f"Unknown protected tool '{request.tool_name}'.")

    return ValidatedRequest(request.tool_name, canonical, _digest(canonical), summary)

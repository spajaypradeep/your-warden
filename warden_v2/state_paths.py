"""Stable local state paths, including a Windows legacy-length fallback."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path


def usable_state_dir(requested: str | Path) -> tuple[Path, bool]:
    """Return the requested state directory unless its generated paths are unsafe.

    The fallback is deterministic per requested path, so the CLI and API use the
    same generated-only location. It is never chosen for normal project paths.
    """
    path = Path(requested).resolve()
    probe = path / ".your-warden" / "assessments" / f"asm_{'f' * 32}.json"
    if len(str(probe)) < 220:
        return path, False
    digest = hashlib.sha256(str(path).encode("utf-8")).hexdigest()[:16]
    fallback = Path(tempfile.gettempdir()) / "your-warden-state" / digest
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback, True

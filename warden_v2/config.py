"""Strict YAML configuration loader. PyYAML is intentionally isolated here."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .policy import PolicyEngine, PolicyError


class ConfigurationError(ValueError):
    pass


def bundled_policy_path(name: str) -> Path:
    """Locate a vetted package policy without accepting arbitrary package paths."""
    if not name or Path(name).name != name or not name.endswith(".yaml"):
        raise ConfigurationError("Bundled policy name is invalid.")
    source = Path(__file__).resolve().parent.parent / "policies" / name
    if source.is_file():
        return source
    from importlib.resources import files
    candidate = Path(str(files("warden_v2").joinpath("data", "policies", name)))
    if not candidate.is_file():
        raise ConfigurationError("Bundled policy is unavailable.")
    return candidate


def load_policy(path: str | Path) -> PolicyEngine:
    try:
        import yaml
    except ImportError as exc:
        raise ConfigurationError("PyYAML is needed only to load YAML policies; core tests can use mappings.") from exc
    try:
        raw: Any = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return PolicyEngine.from_mapping(raw)
    except (OSError, PolicyError, yaml.YAMLError) as exc:
        raise ConfigurationError(f"Policy rejected; gateway must remain fail-closed: {exc}") from exc

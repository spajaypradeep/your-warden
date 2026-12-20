"""Strict YAML configuration loader. PyYAML is intentionally isolated here."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .policy import PolicyEngine, PolicyError


class ConfigurationError(ValueError):
    pass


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

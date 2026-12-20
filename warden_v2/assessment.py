"""Opt-in configuration assessment; never scans host directories or AI clients."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


class AssessmentError(ValueError):
    pass


def load_explicit_configuration(path: str | Path) -> dict[str, Any]:
    """Read only the exact file the caller supplied, with a deliberately small summary."""
    source = Path(path)
    if not source.is_file():
        raise AssessmentError("The explicitly supplied configuration file does not exist.")
    try:
        if source.suffix.lower() == ".json":
            data = json.loads(source.read_text(encoding="utf-8"))
        elif source.suffix.lower() in {".yaml", ".yml"}:
            import yaml
            data = yaml.safe_load(source.read_text(encoding="utf-8"))
        else:
            raise AssessmentError("Configuration assessment supports only YAML and JSON files.")
    except (OSError, json.JSONDecodeError, yaml.YAMLError if 'yaml' in locals() else ValueError) as exc:
        raise AssessmentError("The explicitly supplied configuration could not be parsed.") from exc
    if not isinstance(data, Mapping):
        raise AssessmentError("Configuration must be an object/mapping.")
    return _privacy_summary(data)


def _privacy_summary(value: Mapping[str, Any]) -> dict[str, Any]:
    secret_words = ("token", "secret", "password", "key", "credential", "authorization")
    def walk(item: Any, key: str = "") -> Any:
        if any(word in key.lower() for word in secret_words):
            return "[redacted]"
        if isinstance(item, Mapping):
            return {str(k): walk(v, str(k)) for k, v in item.items()}
        if isinstance(item, list):
            return [walk(v, key) for v in item[:100]]
        if isinstance(item, str):
            return "[value-present]" if len(item) > 80 else item
        return item
    summary = walk(value)
    encoded = json.dumps(summary, sort_keys=True, separators=(",", ":"))
    return {"summary": summary, "fingerprint": hashlib.sha256(encoded.encode("utf-8")).hexdigest(), "top_level_keys": sorted(str(key) for key in value)}

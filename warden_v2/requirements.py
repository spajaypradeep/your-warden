"""Strict, model-independent security requirement profiles for verification."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


class RequirementProfileError(ValueError):
    """A profile was invalid; callers must not silently drop its requirements."""


@dataclass(frozen=True)
class SecurityRequirement:
    requirement_id: str
    category: str
    severity: str
    expected: str
    title: str
    explanation: str


@dataclass(frozen=True)
class RequirementProfile:
    name: str
    version: str
    description: str
    requirements: tuple[SecurityRequirement, ...]


_CATEGORIES = {"identity", "permission", "workspace", "approval", "evidence", "capability", "operational"}
_SEVERITIES = {"critical", "high", "medium", "low"}
_EXPECTED = {"enabled", "disabled", "required"}


def profile_directory() -> Path:
    source_profiles = Path(__file__).resolve().parent.parent / "profiles"
    if source_profiles.is_dir():
        return source_profiles
    # Installed wheels carry the same templates as package data.
    from importlib.resources import files
    return Path(str(files("warden_v2").joinpath("data", "profiles")))


def _profile_from_mapping(data: Mapping[str, Any]) -> RequirementProfile:
    if set(data) - {"profile", "requirements"}:
        raise RequirementProfileError("Profile contains unknown top-level fields.")
    profile = data.get("profile")
    requirements = data.get("requirements")
    if not isinstance(profile, Mapping) or set(profile) - {"name", "version", "description"}:
        raise RequirementProfileError("Profile metadata must contain only name, version, and description.")
    if not all(isinstance(profile.get(key), str) and profile[key].strip() for key in ("name", "version", "description")):
        raise RequirementProfileError("Profile name, version, and description must be non-empty text.")
    if not isinstance(requirements, list) or not requirements:
        raise RequirementProfileError("Profile must contain at least one requirement.")
    parsed: list[SecurityRequirement] = []
    seen: set[str] = set()
    for item in requirements:
        allowed = {"id", "category", "severity", "expected", "title", "explanation"}
        if not isinstance(item, Mapping) or set(item) - allowed or set(item) != allowed:
            raise RequirementProfileError("Every requirement must contain id, category, severity, expected, title, explanation.")
        values = {key: item.get(key) for key in allowed}
        if not all(isinstance(value, str) and value.strip() for value in values.values()):
            raise RequirementProfileError("Every requirement field must be non-empty text.")
        requirement_id = str(values["id"])
        if requirement_id in seen:
            raise RequirementProfileError(f"Duplicate requirement id '{requirement_id}'.")
        if values["category"] not in _CATEGORIES or values["severity"] not in _SEVERITIES or values["expected"] not in _EXPECTED:
            raise RequirementProfileError("Requirement has unsupported category, severity, or expected value.")
        seen.add(requirement_id)
        parsed.append(SecurityRequirement(requirement_id, str(values["category"]), str(values["severity"]),
                                          str(values["expected"]), str(values["title"]), str(values["explanation"])))
    return RequirementProfile(str(profile["name"]), str(profile["version"]), str(profile["description"]), tuple(parsed))


def load_profile(path: str | Path) -> RequirementProfile:
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - dependency error is tested at CLI boundary
        raise RequirementProfileError("PyYAML is required to load requirement profiles.") from exc
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise RequirementProfileError(f"Cannot load requirement profile: {type(exc).__name__}.") from exc
    if not isinstance(data, Mapping):
        raise RequirementProfileError("Requirement profile must be a YAML mapping.")
    return _profile_from_mapping(data)


def load_builtin_profile(name: str) -> RequirementProfile:
    safe_name = name.strip().lower().replace("_", "-")
    if not safe_name or "/" in safe_name or "\\" in safe_name or safe_name.startswith("."):
        raise RequirementProfileError("Profile name is invalid.")
    path = profile_directory() / f"{safe_name}.yaml"
    if not path.is_file():
        available = ", ".join(list_builtin_profiles())
        raise RequirementProfileError(f"Unknown profile '{name}'. Available profiles: {available}.")
    return load_profile(path)


def list_builtin_profiles() -> list[str]:
    return sorted(path.stem for path in profile_directory().glob("*.yaml"))

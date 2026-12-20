"""Explicit-file, read-only configuration assessments for documented providers."""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import yaml


class ProviderAssessmentError(ValueError):
    pass


def example_provider_directory() -> Path:
    """Locate bundled synthetic fixtures in a checkout or installed wheel.

    They are teaching/demo inputs only; the function never discovers an
    installed provider configuration or searches personal directories.
    """
    source = Path(__file__).resolve().parent.parent / "examples" / "providers"
    if source.is_dir():
        return source
    from importlib.resources import files
    return Path(str(files("warden_v2").joinpath("data", "examples", "providers")))


@dataclass(frozen=True)
class ConfigurationInventory:
    provider: str
    schema_support: str
    source_file_name: str
    assessment_date: str
    provider_version: str
    declared_workspace_settings: Mapping[str, str]
    declared_approval_preferences: Mapping[str, str]
    declared_mcp_servers: tuple[str, ...]
    declared_sandbox_preferences: Mapping[str, str]
    permission_categories: Mapping[str, str]
    unknown_settings: tuple[str, ...]
    limitations: tuple[str, ...]
    documentation_url: str
    fingerprint: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _read(path: str | Path, suffixes: set[str]) -> tuple[Path, Mapping[str, Any]]:
    source = Path(path)
    if not source.is_file() or source.suffix.lower() not in suffixes:
        raise ProviderAssessmentError("Selected configuration file is missing or has an unsupported extension.")
    try:
        if source.suffix.lower() == ".toml":
            data = tomllib.loads(source.read_text(encoding="utf-8"))
        elif source.suffix.lower() == ".json":
            data = json.loads(source.read_text(encoding="utf-8"))
        else:
            data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError, yaml.YAMLError) as exc:
        raise ProviderAssessmentError("Selected configuration is invalid and was not assessed.") from exc
    if not isinstance(data, Mapping):
        raise ProviderAssessmentError("Selected configuration must be an object/mapping.")
    return source, data


def _text(value: Any) -> str:
    if isinstance(value, bool): return "enabled" if value else "disabled"
    if value is None: return "unknown"
    return str(value)[:120]


def _fingerprint(provider: str, data: Mapping[str, Any]) -> str:
    # Keys/types only: raw values (and secrets) never affect exported evidence.
    def shape(item: Any) -> Any:
        if isinstance(item, Mapping): return {str(k): shape(v) for k, v in item.items()}
        if isinstance(item, list): return [shape(v) for v in item[:50]]
        return type(item).__name__
    return hashlib.sha256(json.dumps({"provider": provider, "shape": shape(data)}, sort_keys=True).encode()).hexdigest()


def _inventory(provider: str, source: Path, data: Mapping[str, Any], *, schema: str, docs: str, workspace: Mapping[str, str] = {}, approvals: Mapping[str, str] = {}, mcp: tuple[str, ...] = (), sandbox: Mapping[str, str] = {}, permissions: Mapping[str, str] = {}, known: set[str] = set(), limitations: tuple[str, ...] = ()) -> ConfigurationInventory:
    return ConfigurationInventory(provider, schema, source.name, datetime.now(timezone.utc).isoformat(), "not declared by configuration", dict(workspace), dict(approvals), mcp, dict(sandbox), dict(permissions), tuple(sorted(str(key) for key in data if key not in known)), limitations + ("Configuration observations are DECLARED only; runtime behavior is RUNTIME_UNVERIFIED.", "No provider process was launched, changed, or searched for."), docs, _fingerprint(provider, data))


def assess_claude_code(path: str | Path) -> ConfigurationInventory:
    source, data = _read(path, {".json"})
    permissions = data.get("permissions", {})
    if not isinstance(permissions, Mapping): raise ProviderAssessmentError("Claude Code permissions must be an object when present.")
    return _inventory("claude-code", source, data, schema="documented JSON settings; no explicit config version", docs="https://code.claude.com/docs/en/settings", workspace={"additional_directories": _text(len(permissions.get("additionalDirectories", [])) if isinstance(permissions.get("additionalDirectories", []), list) else "UNKNOWN")}, approvals={"default_mode": _text(permissions.get("defaultMode"))}, permissions={name: f"DECLARED ({len(value) if isinstance(value, list) else 'invalid'})" for name, value in permissions.items() if name in {"allow", "ask", "deny"}}, known={"$schema", "permissions", "hooks", "env", "model", "includeCoAuthoredBy"}, limitations=("Only documented JSON settings structure is assessed; precedence/managed settings are not resolved.",))


def assess_codex(path: str | Path) -> ConfigurationInventory:
    source, data = _read(path, {".toml"})
    writable = data.get("sandbox_workspace_write", {})
    if not isinstance(writable, Mapping): raise ProviderAssessmentError("Codex sandbox_workspace_write must be a table when present.")
    mcp = data.get("mcp_servers", {})
    if not isinstance(mcp, Mapping): raise ProviderAssessmentError("Codex mcp_servers must be a table when present.")
    return _inventory("codex", source, data, schema="documented TOML config; no explicit config version", docs="https://developers.openai.com/docs/config-file/config-basic", workspace={"writable_roots": f"DECLARED ({len(writable.get('writable_roots', [])) if isinstance(writable.get('writable_roots', []), list) else 'UNKNOWN'})"}, approvals={"approval_policy": _text(data.get("approval_policy"))}, mcp=tuple(sorted(str(key) for key in mcp)), sandbox={"sandbox_mode": _text(data.get("sandbox_mode"))}, permissions={"approval_policy": "DECLARED" if "approval_policy" in data else "DOCUMENTED_DEFAULT"}, known={"model", "approval_policy", "sandbox_mode", "sandbox_workspace_write", "mcp_servers", "profiles"}, limitations=("Project trust, requirements.toml, flags, and managed configuration are not resolved.",))


def assess_gemini_cli(path: str | Path) -> ConfigurationInventory:
    source, data = _read(path, {".json"})
    security, tools, mcp = data.get("security", {}), data.get("tools", {}), data.get("mcpServers", {})
    if not all(isinstance(value, Mapping) for value in (security, tools, mcp)): raise ProviderAssessmentError("Gemini CLI security, tools, and mcpServers must be objects when present.")
    trust = security.get("folderTrust", {})
    return _inventory("gemini-cli", source, data, schema="documented settings.json, nested structure noted as v0.3.0+", docs="https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/configuration.md", workspace={"folder_trust": _text(trust.get("enabled")) if isinstance(trust, Mapping) else "UNKNOWN"}, approvals={"disable_always_allow": _text(security.get("disableAlwaysAllow"))}, mcp=tuple(sorted(str(key) for key in mcp)), sandbox={"tools_sandbox": _text(tools.get("sandbox"))}, permissions={"allowed_tools": f"DECLARED ({len(tools.get('allowed', [])) if isinstance(tools.get('allowed', []), list) else 'UNKNOWN'})"}, known={"security", "tools", "mcpServers", "telemetry", "general", "context", "policyPaths", "adminPolicyPaths"}, limitations=("Configuration-layer precedence and environment-variable resolution are not evaluated.",))


def assess_generic(path: str | Path) -> ConfigurationInventory:
    source, data = _read(path, {".json", ".yaml", ".yml"})
    return _inventory("generic", source, data, schema="generic mapping", docs="", known=set(), limitations=("Generic provider has no product-specific semantic interpretation.",))


def assess(provider: str, path: str | Path) -> ConfigurationInventory:
    handlers = {"claude-code": assess_claude_code, "codex": assess_codex, "gemini-cli": assess_gemini_cli, "generic": assess_generic}
    try: return handlers[provider](path)
    except KeyError as exc: raise ProviderAssessmentError("Unsupported provider. Use claude-code, codex, gemini-cli, or generic.") from exc

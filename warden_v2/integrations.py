"""Read-only compatibility declarations, not claims of third-party certification."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class IntegrationRecord:
    provider: str
    supported_versions: str
    configuration_assessment: str
    runtime_verification: str
    evidence_availability: str
    limitations: str
    last_verified: str
    status: str


def integration_registry() -> tuple[IntegrationRecord, ...]:
    return (
        IntegrationRecord("Your Warden native", "local prototype", "IMPLEMENTED", "IMPLEMENTED", "local JSON/Markdown/HTML", "Synthetic fixtures only; no OS isolation proof.", "2026-12-20", "IMPLEMENTED"),
        IntegrationRecord("Synthetic MCP client", "local stdio demonstration", "IMPLEMENTED", "IMPLEMENTED", "MCP client output and audit", "Only the bundled synthetic MCP server is tested.", "2026-12-20", "IMPLEMENTED"),
        IntegrationRecord("Generic configuration", "YAML supplied explicitly", "IMPLEMENTED", "UNSUPPORTED", "fingerprint and sanitized summary", "Schema is generic; configuration presence is not runtime proof.", "2026-12-20", "IMPLEMENTED"),
        IntegrationRecord("Claude Code", "documented JSON settings; version not declared", "IMPLEMENTED", "UNSUPPORTED", "redacted declared-permission inventory", "Explicit selected file only; managed precedence and runtime behavior are not tested.", "2026-12-20", "PARTIAL"),
        IntegrationRecord("OpenAI Codex", "documented TOML config; version not declared", "IMPLEMENTED", "UNSUPPORTED", "redacted declared approval/sandbox/MCP inventory", "Explicit selected file only; requirements, trust, and runtime behavior are not tested.", "2026-12-20", "PARTIAL"),
        IntegrationRecord("Gemini CLI", "documented nested JSON settings v0.3.0+", "IMPLEMENTED", "UNSUPPORTED", "redacted declared security/sandbox/MCP inventory", "Explicit selected file only; precedence and runtime behavior are not tested.", "2026-12-20", "PARTIAL"),
        IntegrationRecord("Cursor", "not assessed", "UNSUPPORTED", "UNSUPPORTED", "none", "Provider adapter is planned.", "", "PLANNED"),
        IntegrationRecord("Docker development environment", "not certified", "PARTIAL", "UNSUPPORTED", "Compose configuration validation", "Compose runtime was not started or isolated end-to-end.", "2026-12-20", "PARTIAL"),
    )


def registry_as_dicts() -> list[dict[str, str]]:
    return [asdict(record) for record in integration_registry()]

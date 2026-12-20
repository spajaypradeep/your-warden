"""Deterministic, ordered policy evaluation with strict validation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import urlparse

from .models import Effect, Identity, PolicyDecision, ValidatedRequest


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class Rule:
    rule_id: str
    effect: Effect
    match: Mapping[str, Any]
    explanation: str


class PolicyEngine:
    """First matching rule wins; no match is an explicit default deny."""

    def __init__(self, version: str, rules: list[Rule]):
        if not version or not rules:
            raise PolicyError("Policy requires a version and at least one rule.")
        self.version = version
        self.rules = rules

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "PolicyEngine":
        if not isinstance(data, Mapping) or set(data) - {"version", "rules", "description"}:
            raise PolicyError("Policy contains unknown top-level fields.")
        raw_rules = data.get("rules")
        if not isinstance(data.get("version"), str) or not isinstance(raw_rules, list):
            raise PolicyError("Policy version must be text and rules must be a list.")
        rules: list[Rule] = []
        identifiers: set[str] = set()
        for raw in raw_rules:
            if not isinstance(raw, Mapping) or set(raw) - {"id", "effect", "match", "explanation"}:
                raise PolicyError("Every rule must contain only id, effect, match, explanation.")
            rule_id, effect, match, explanation = raw.get("id"), raw.get("effect"), raw.get("match"), raw.get("explanation")
            if not isinstance(rule_id, str) or rule_id in identifiers or not isinstance(match, Mapping) or not isinstance(explanation, str):
                raise PolicyError("Rules require a unique id, object match, and explanation.")
            try:
                enum_effect = Effect(effect)
            except ValueError as exc:
                raise PolicyError(f"Rule {rule_id} has invalid effect.") from exc
            allowed_match = {"tool", "roles", "workspaces", "destination_hosts", "file_names", "extensions"}
            if set(match) - allowed_match or not isinstance(match.get("tool"), str):
                raise PolicyError(f"Rule {rule_id} has invalid match fields or no tool.")
            for list_field in ("roles", "workspaces", "destination_hosts", "file_names", "extensions"):
                if list_field in match and (not isinstance(match[list_field], list) or not all(isinstance(x, str) for x in match[list_field])):
                    raise PolicyError(f"Rule {rule_id} field {list_field} must be list[str].")
            identifiers.add(rule_id)
            rules.append(Rule(rule_id, enum_effect, dict(match), explanation))
        return cls(data["version"], rules)

    def evaluate(self, identity: Identity, request: ValidatedRequest) -> PolicyDecision:
        for rule in self.rules:
            if self._matches(rule, identity, request):
                return PolicyDecision(rule.effect, rule.rule_id, rule.explanation, self.version)
        return PolicyDecision(Effect.DENY, "default-deny", "No policy rule authorizes this protected tool request.", self.version)

    @staticmethod
    def _matches(rule: Rule, identity: Identity, request: ValidatedRequest) -> bool:
        match = rule.match
        if match["tool"] != request.tool_name:
            return False
        if "roles" in match and identity.role not in match["roles"]:
            return False
        if "workspaces" in match and request.canonical_arguments.get("workspace") not in match["workspaces"]:
            return False
        if "destination_hosts" in match:
            host = urlparse(str(request.canonical_arguments.get("destination", ""))).netloc
            if host not in match["destination_hosts"]:
                return False
        if "file_names" in match and request.canonical_arguments.get("file_name") not in match["file_names"]:
            return False
        if "extensions" in match and request.canonical_arguments.get("extension") not in match["extensions"]:
            return False
        return True

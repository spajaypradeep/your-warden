"""Dependency-free immutable-ish data structures shared by the enforcement core."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class Effect(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


class ExecutionStatus(str, Enum):
    NOT_EXECUTED = "NOT_EXECUTED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class Identity:
    identity_id: str
    role: str
    can_request: bool = True
    can_approve: bool = False
    workspaces: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class TrustedSession:
    session_id: str
    identity: Identity


@dataclass(frozen=True)
class ToolRequest:
    tool_name: str
    arguments: Mapping[str, Any]
    approval_id: str | None = None


@dataclass(frozen=True)
class ValidatedRequest:
    tool_name: str
    canonical_arguments: Mapping[str, Any]
    request_digest: str
    summary: str


@dataclass(frozen=True)
class PolicyDecision:
    effect: Effect
    rule_id: str
    explanation: str
    policy_version: str


@dataclass(frozen=True)
class GatewayResult:
    request_id: str
    decision: PolicyDecision
    execution_status: ExecutionStatus
    explanation: str
    audit_event_id: str
    approval_id: str | None = None
    result: Mapping[str, Any] | None = None

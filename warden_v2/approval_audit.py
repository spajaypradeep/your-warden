"""Idempotently project durable approval lifecycle events into the audit chain."""

from __future__ import annotations

from dataclasses import dataclass

from .approvals import ApprovalStore
from .audit import AuditStore


@dataclass(frozen=True)
class ProjectionResult:
    delivered: int
    pending: int
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


class ApprovalAuditProjector:
    """A retry-safe transactional-outbox consumer.

    Delivery occurs in two durable operations because approval state and audit
    storage may be separate databases. The audit store's unique
    ``source_event_id`` makes the first write idempotent. If a process stops
    between the two writes, the later retry finds the original audit event and
    merely marks the outbox event delivered.
    """

    def __init__(self, approvals: ApprovalStore, audit: AuditStore):
        self.approvals = approvals
        self.audit = audit

    def sync(self, limit: int = 100) -> ProjectionResult:
        delivered = 0
        errors: list[str] = []
        events = self.approvals.pending_audit_events(limit)
        for event in events:
            try:
                audit_event_id = self.audit.record(
                    session_id=str(event["request_correlation_id"]),
                    identity_id=str(event["actor_identity_id"]),
                    tool_name=str(event["tool_name"]),
                    decision=str(event["lifecycle_event"]),
                    rule_id="approval-lifecycle",
                    explanation=(
                        f"Approval state transitioned from {event['previous_status'] or 'NONE'} "
                        f"to {event['resulting_status']}."
                    ),
                    approval_id=str(event["approval_id"]),
                    execution_status="NOT_EXECUTED",
                    request_digest=str(event["request_digest"]),
                    metadata={
                        "record_type": "approval_lifecycle",
                        "approval_event_id": str(event["event_id"]),
                        "event_order": int(event["event_order"]),
                        "previous_state": str(event["previous_status"]),
                        "resulting_state": str(event["resulting_status"]),
                        "policy_version": str(event["policy_version"]),
                        "reason": event["reason"],
                        "integrity": "approval-outbox-v1",
                    },
                    source_event_id=str(event["event_id"]),
                    correlation_id=str(event["request_correlation_id"]),
                )
                self.approvals.mark_audited(str(event["event_id"]), audit_event_id)
                delivered += 1
            except Exception as exc:  # Keep the durable outbox PENDING for retry.
                message = f"{event['event_id']}: {type(exc).__name__}"
                errors.append(message)
                try:
                    self.approvals.mark_audit_failure(str(event["event_id"]), message)
                except Exception as mark_exc:
                    errors.append(f"{event['event_id']}: acknowledgement {type(mark_exc).__name__}")
        pending = len(self.approvals.pending_audit_events(limit=500))
        return ProjectionResult(delivered, pending, tuple(errors))

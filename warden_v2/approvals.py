"""Request-bound approval state with a durable, idempotent audit outbox.

Approval state and the gateway audit can live in separate SQLite files. SQLite
cannot make that a distributed atomic transaction, so every state transition
first writes an immutable lifecycle event in the *same* transaction as the
state update. ``ApprovalAuditProjector`` can then deliver that outbox event to
the hash chain repeatedly and safely after interruption.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 3
_TERMINAL = {"REJECTED", "REVOKED", "CONSUMED", "EXPIRED"}
_LIFECYCLE = {
    "CREATED": "APPROVAL_REQUESTED",
    "APPROVED": "APPROVAL_GRANTED",
    "REJECTED": "APPROVAL_REJECTED",
    "EXPIRED": "APPROVAL_EXPIRED",
    "REVOKED": "APPROVAL_REVOKED",
    "CONSUMED": "APPROVAL_CONSUMED",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _safe_reason(reason: str | None) -> str | None:
    if reason is None:
        return None
    # Reasons are reviewer-facing summaries, never a place for request bodies.
    return " ".join(reason.strip().split())[:200] or None


class ApprovalStore:
    """SQLite approval state machine with single-use and expiry enforcement."""

    def __init__(self, database_path: str | Path):
        self.path = str(database_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, isolation_level=None, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=5000")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @staticmethod
    def _rollback(conn: sqlite3.Connection) -> None:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass

    def _initialize(self) -> None:
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("CREATE TABLE IF NOT EXISTS approval_schema (version INTEGER NOT NULL)")
            if conn.execute("SELECT version FROM approval_schema LIMIT 1").fetchone() is None:
                conn.execute("INSERT INTO approval_schema VALUES (1)")
            conn.execute("""CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY, requester_identity_id TEXT NOT NULL,
                tool_name TEXT NOT NULL, request_digest TEXT NOT NULL, policy_version TEXT NOT NULL,
                created_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL,
                approver_identity_id TEXT, consumed_at TEXT, rejection_reason TEXT,
                revoked_at TEXT, revoked_by_identity_id TEXT, revocation_reason TEXT)""")
            approval_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(approvals)")}
            for name, statement in (
                ("revoked_at", "ALTER TABLE approvals ADD COLUMN revoked_at TEXT"),
                ("revoked_by_identity_id", "ALTER TABLE approvals ADD COLUMN revoked_by_identity_id TEXT"),
                ("revocation_reason", "ALTER TABLE approvals ADD COLUMN revocation_reason TEXT"),
            ):
                if name not in approval_columns:
                    conn.execute(statement)
            conn.execute("""CREATE TABLE IF NOT EXISTS approval_events (
                event_id TEXT PRIMARY KEY, approval_id TEXT NOT NULL, timestamp TEXT NOT NULL,
                actor_identity_id TEXT NOT NULL, event_type TEXT NOT NULL, reason TEXT,
                lifecycle_event TEXT NOT NULL DEFAULT '', request_correlation_id TEXT NOT NULL DEFAULT '',
                previous_status TEXT NOT NULL DEFAULT '', resulting_status TEXT NOT NULL DEFAULT '',
                policy_version TEXT NOT NULL DEFAULT '', event_order INTEGER,
                audit_status TEXT NOT NULL DEFAULT 'PENDING', audit_event_id TEXT,
                audit_error TEXT, audit_attempts INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (approval_id) REFERENCES approvals(approval_id))""")
            event_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(approval_events)")}
            migrations = (
                ("lifecycle_event", "ALTER TABLE approval_events ADD COLUMN lifecycle_event TEXT NOT NULL DEFAULT ''"),
                ("request_correlation_id", "ALTER TABLE approval_events ADD COLUMN request_correlation_id TEXT NOT NULL DEFAULT ''"),
                ("previous_status", "ALTER TABLE approval_events ADD COLUMN previous_status TEXT NOT NULL DEFAULT ''"),
                ("resulting_status", "ALTER TABLE approval_events ADD COLUMN resulting_status TEXT NOT NULL DEFAULT ''"),
                ("policy_version", "ALTER TABLE approval_events ADD COLUMN policy_version TEXT NOT NULL DEFAULT ''"),
                ("event_order", "ALTER TABLE approval_events ADD COLUMN event_order INTEGER"),
                ("audit_status", "ALTER TABLE approval_events ADD COLUMN audit_status TEXT NOT NULL DEFAULT 'PENDING'"),
                ("audit_event_id", "ALTER TABLE approval_events ADD COLUMN audit_event_id TEXT"),
                ("audit_error", "ALTER TABLE approval_events ADD COLUMN audit_error TEXT"),
                ("audit_attempts", "ALTER TABLE approval_events ADD COLUMN audit_attempts INTEGER NOT NULL DEFAULT 0"),
            )
            for name, statement in migrations:
                if name not in event_columns:
                    conn.execute(statement)
            conn.execute("UPDATE approval_events SET event_order=rowid WHERE event_order IS NULL")
            for old, lifecycle in _LIFECYCLE.items():
                conn.execute("UPDATE approval_events SET lifecycle_event=? WHERE event_type=? AND lifecycle_event=''", (lifecycle, old))
            conn.execute("""UPDATE approval_events SET policy_version=(
                SELECT policy_version FROM approvals WHERE approvals.approval_id=approval_events.approval_id
            ) WHERE policy_version=''""")
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_approval_event_order ON approval_events(event_order)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_approval_events_approval_order ON approval_events(approval_id,event_order)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_approval_events_outbox ON approval_events(audit_status,event_order)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_approvals_status ON approvals(status,expires_at)")
            conn.execute("UPDATE approval_schema SET version=?", (SCHEMA_VERSION,))
        finally:
            conn.close()

    def schema_version(self) -> int:
        conn = self._connect()
        try:
            return int(conn.execute("SELECT version FROM approval_schema LIMIT 1").fetchone()[0])
        finally:
            conn.close()

    @staticmethod
    def _next_order(conn: sqlite3.Connection) -> int:
        return int(conn.execute("SELECT COALESCE(MAX(event_order),0)+1 FROM approval_events").fetchone()[0])

    def _record_event(
        self, conn: sqlite3.Connection, *, approval_id: str, actor: str, event_type: str,
        previous_status: str, resulting_status: str, policy_version: str,
        correlation_id: str, reason: str | None = None,
    ) -> str:
        event_id = f"ape_{uuid.uuid4().hex}"
        conn.execute(
            """INSERT INTO approval_events
               (event_id,approval_id,timestamp,actor_identity_id,event_type,reason,lifecycle_event,
                request_correlation_id,previous_status,resulting_status,policy_version,event_order,
                audit_status,audit_attempts)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
            (event_id, approval_id, _iso(_now()), actor, event_type, _safe_reason(reason),
             _LIFECYCLE[event_type], correlation_id, previous_status, resulting_status,
             policy_version, self._next_order(conn), "PENDING"),
        )
        return event_id

    def _expire(self, conn: sqlite3.Connection, approval_id: str) -> bool:
        row = conn.execute("SELECT status,policy_version FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
        if row is None or str(row["status"]) not in {"PENDING", "APPROVED"}:
            return False
        result = conn.execute(
            "UPDATE approvals SET status='EXPIRED' WHERE approval_id=? AND status IN ('PENDING','APPROVED') AND expires_at<=?",
            (approval_id, _iso(_now())),
        )
        if result.rowcount != 1:
            return False
        self._record_event(
            conn, approval_id=approval_id, actor="system:expiry", event_type="EXPIRED",
            previous_status=str(row["status"]), resulting_status="EXPIRED", policy_version=str(row["policy_version"]),
            correlation_id=f"approval:{approval_id}", reason="Approval expired before use",
        )
        return True

    def _expire_all(self, conn: sqlite3.Connection) -> int:
        ids = [str(row[0]) for row in conn.execute("SELECT approval_id FROM approvals WHERE status IN ('PENDING','APPROVED') AND expires_at<=?", (_iso(_now()),))]
        return sum(self._expire(conn, approval_id) for approval_id in ids)

    def create(
        self, requester_identity_id: str, tool_name: str, request_digest: str, policy_version: str,
        ttl_seconds: int = 300, correlation_id: str | None = None,
    ) -> str:
        if ttl_seconds <= 0:
            raise ValueError("Approval TTL must be positive.")
        approval_id, now = f"apr_{uuid.uuid4().hex}", _now()
        correlation_id = correlation_id or f"approval:{approval_id}"
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """INSERT INTO approvals (approval_id,requester_identity_id,tool_name,request_digest,policy_version,
                   created_at,expires_at,status) VALUES (?,?,?,?,?,?,?,?)""",
                (approval_id, requester_identity_id, tool_name, request_digest, policy_version,
                 _iso(now), _iso(now + timedelta(seconds=ttl_seconds)), "PENDING"),
            )
            self._record_event(
                conn, approval_id=approval_id, actor=requester_identity_id, event_type="CREATED",
                previous_status="", resulting_status="PENDING", policy_version=policy_version,
                correlation_id=correlation_id, reason="Approval requested",
            )
            conn.execute("COMMIT")
            return approval_id
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def approve(self, approval_id: str, approver_identity_id: str, requester_identity_id: str, correlation_id: str | None = None) -> bool:
        if approver_identity_id == requester_identity_id:
            return False
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._expire(conn, approval_id)
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            if row is None or str(row["status"]) != "PENDING" or str(row["requester_identity_id"]) != requester_identity_id:
                conn.execute("ROLLBACK")
                return False
            result = conn.execute("UPDATE approvals SET status='APPROVED', approver_identity_id=? WHERE approval_id=? AND status='PENDING'", (approver_identity_id, approval_id))
            if result.rowcount == 1:
                self._record_event(
                    conn, approval_id=approval_id, actor=approver_identity_id, event_type="APPROVED",
                    previous_status="PENDING", resulting_status="APPROVED", policy_version=str(row["policy_version"]),
                    correlation_id=correlation_id or f"approval:{approval_id}", reason="Approved by independent reviewer",
                )
            conn.execute("COMMIT")
            return result.rowcount == 1
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def reject(self, approval_id: str, approver_identity_id: str, reason: str = "Rejected by reviewer", correlation_id: str | None = None) -> bool:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._expire(conn, approval_id)
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            if row is None or str(row["status"]) != "PENDING":
                conn.execute("ROLLBACK")
                return False
            clean_reason = _safe_reason(reason) or "Rejected by reviewer"
            result = conn.execute("UPDATE approvals SET status='REJECTED', approver_identity_id=?, rejection_reason=? WHERE approval_id=? AND status='PENDING'", (approver_identity_id, clean_reason, approval_id))
            if result.rowcount == 1:
                self._record_event(
                    conn, approval_id=approval_id, actor=approver_identity_id, event_type="REJECTED",
                    previous_status="PENDING", resulting_status="REJECTED", policy_version=str(row["policy_version"]),
                    correlation_id=correlation_id or f"approval:{approval_id}", reason=clean_reason,
                )
            conn.execute("COMMIT")
            return result.rowcount == 1
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def revoke(self, approval_id: str, reviewer_identity_id: str, reason: str, correlation_id: str | None = None) -> bool:
        """Atomically revoke a pending/approved approval; consumed state remains history."""
        clean_reason = _safe_reason(reason)
        if not reviewer_identity_id or clean_reason is None:
            return False
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._expire(conn, approval_id)
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            if row is None or str(row["status"]) not in {"PENDING", "APPROVED"}:
                conn.execute("ROLLBACK")
                return False
            previous = str(row["status"])
            result = conn.execute(
                """UPDATE approvals SET status='REVOKED', revoked_at=?, revoked_by_identity_id=?, revocation_reason=?
                   WHERE approval_id=? AND status IN ('PENDING','APPROVED')""",
                (_iso(_now()), reviewer_identity_id, clean_reason, approval_id),
            )
            if result.rowcount == 1:
                self._record_event(
                    conn, approval_id=approval_id, actor=reviewer_identity_id, event_type="REVOKED",
                    previous_status=previous, resulting_status="REVOKED", policy_version=str(row["policy_version"]),
                    correlation_id=correlation_id or f"approval:{approval_id}", reason=clean_reason,
                )
            conn.execute("COMMIT")
            return result.rowcount == 1
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def consume(self, approval_id: str, requester_identity_id: str, tool_name: str, request_digest: str, policy_version: str, correlation_id: str | None = None) -> bool:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._expire(conn, approval_id)
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            valid = bool(
                row and row["status"] == "APPROVED" and row["requester_identity_id"] == requester_identity_id
                and row["tool_name"] == tool_name and row["request_digest"] == request_digest
                and row["policy_version"] == policy_version
            )
            if not valid:
                conn.execute("ROLLBACK")
                return False
            result = conn.execute("UPDATE approvals SET status='CONSUMED', consumed_at=? WHERE approval_id=? AND status='APPROVED'", (_iso(_now()), approval_id))
            if result.rowcount == 1:
                self._record_event(
                    conn, approval_id=approval_id, actor=requester_identity_id, event_type="CONSUMED",
                    previous_status="APPROVED", resulting_status="CONSUMED", policy_version=policy_version,
                    correlation_id=correlation_id or f"approval:{approval_id}", reason="Approval consumed for exactly one matching request",
                )
            conn.execute("COMMIT")
            return result.rowcount == 1
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def list(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            self._expire_all(conn)
            rows = [dict(row) for row in conn.execute("SELECT * FROM approvals ORDER BY created_at, approval_id")]
            conn.execute("COMMIT")
            return rows
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def get(self, approval_id: str) -> dict[str, Any] | None:
        return next((item for item in self.list() if item["approval_id"] == approval_id), None)

    def events(self, approval_id: str) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute("SELECT * FROM approval_events WHERE approval_id=? ORDER BY event_order", (approval_id,))]
        finally:
            conn.close()

    def pending_audit_events(self, limit: int = 100) -> list[dict[str, Any]]:
        """Read durable outbox events joined to non-sensitive approval binding data."""
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute(
                """SELECT e.*, a.tool_name, a.request_digest FROM approval_events e
                   JOIN approvals a ON a.approval_id=e.approval_id
                   WHERE e.audit_status='PENDING' ORDER BY e.event_order LIMIT ?""",
                (min(max(int(limit), 1), 500),),
            )]
        finally:
            conn.close()

    def mark_audited(self, event_id: str, audit_event_id: str) -> bool:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            result = conn.execute(
                """UPDATE approval_events SET audit_status='DELIVERED',audit_event_id=?,audit_error=NULL,
                   audit_attempts=audit_attempts+1 WHERE event_id=? AND audit_status='PENDING'""",
                (audit_event_id, event_id),
            )
            conn.execute("COMMIT")
            return result.rowcount == 1
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

    def mark_audit_failure(self, event_id: str, error: str) -> None:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("UPDATE approval_events SET audit_error=?,audit_attempts=audit_attempts+1 WHERE event_id=? AND audit_status='PENDING'", (_safe_reason(error) or "Audit projection failed", event_id))
            conn.execute("COMMIT")
        except Exception:
            self._rollback(conn)
            raise
        finally:
            conn.close()

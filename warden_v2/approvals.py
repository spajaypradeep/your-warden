"""Request-bound approval state, including atomic reviewer revocation."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 2


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


class ApprovalStore:
    """SQLite approval state machine.

    ``REVOKED`` only means a pending or approved request can no longer execute.
    It never claims to undo an already ``CONSUMED`` operation.
    """

    def __init__(self, database_path: str | Path):
        self.path = str(database_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        conn = self._connect()
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS approval_schema (version INTEGER NOT NULL)")
            if conn.execute("SELECT version FROM approval_schema LIMIT 1").fetchone() is None:
                conn.execute("INSERT INTO approval_schema VALUES (1)")
            conn.execute("""CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY, requester_identity_id TEXT NOT NULL,
                tool_name TEXT NOT NULL, request_digest TEXT NOT NULL, policy_version TEXT NOT NULL,
                created_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL,
                approver_identity_id TEXT, consumed_at TEXT, rejection_reason TEXT)""")
            columns = {row[1] for row in conn.execute("PRAGMA table_info(approvals)")}
            for name, statement in (("revoked_at", "ALTER TABLE approvals ADD COLUMN revoked_at TEXT"), ("revoked_by_identity_id", "ALTER TABLE approvals ADD COLUMN revoked_by_identity_id TEXT"), ("revocation_reason", "ALTER TABLE approvals ADD COLUMN revocation_reason TEXT")):
                if name not in columns:
                    conn.execute(statement)
            conn.execute("""CREATE TABLE IF NOT EXISTS approval_events (
                event_id TEXT PRIMARY KEY, approval_id TEXT NOT NULL, timestamp TEXT NOT NULL,
                actor_identity_id TEXT NOT NULL, event_type TEXT NOT NULL, reason TEXT)""")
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
    def _record_event(conn: sqlite3.Connection, approval_id: str, actor: str, event_type: str, reason: str | None = None) -> None:
        conn.execute("INSERT INTO approval_events VALUES (?,?,?,?,?,?)", (f"ape_{uuid.uuid4().hex}", approval_id, _iso(_now()), actor, event_type, reason))

    @staticmethod
    def _expire(conn: sqlite3.Connection, approval_id: str) -> None:
        conn.execute("UPDATE approvals SET status='EXPIRED' WHERE approval_id=? AND status IN ('PENDING','APPROVED') AND expires_at<=?", (approval_id, _iso(_now())))

    def create(self, requester_identity_id: str, tool_name: str, request_digest: str, policy_version: str, ttl_seconds: int = 300) -> str:
        if ttl_seconds <= 0:
            raise ValueError("Approval TTL must be positive.")
        approval_id, now = f"apr_{uuid.uuid4().hex}", _now()
        conn = self._connect()
        try:
            conn.execute("INSERT INTO approvals (approval_id, requester_identity_id, tool_name, request_digest, policy_version, created_at, expires_at, status) VALUES (?,?,?,?,?,?,?,?)", (approval_id, requester_identity_id, tool_name, request_digest, policy_version, _iso(now), _iso(now + timedelta(seconds=ttl_seconds)), "PENDING"))
            self._record_event(conn, approval_id, requester_identity_id, "CREATED")
        finally:
            conn.close()
        return approval_id

    def approve(self, approval_id: str, approver_identity_id: str, requester_identity_id: str) -> bool:
        if approver_identity_id == requester_identity_id:
            return False
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE"); self._expire(conn, approval_id)
            result = conn.execute("UPDATE approvals SET status='APPROVED', approver_identity_id=? WHERE approval_id=? AND status='PENDING'", (approver_identity_id, approval_id))
            if result.rowcount == 1:
                self._record_event(conn, approval_id, approver_identity_id, "APPROVED")
            conn.execute("COMMIT")
            return result.rowcount == 1
        finally:
            conn.close()

    def reject(self, approval_id: str, approver_identity_id: str, reason: str = "Rejected by reviewer") -> bool:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE"); self._expire(conn, approval_id)
            result = conn.execute("UPDATE approvals SET status='REJECTED', approver_identity_id=?, rejection_reason=? WHERE approval_id=? AND status='PENDING'", (approver_identity_id, reason[:200], approval_id))
            if result.rowcount == 1:
                self._record_event(conn, approval_id, approver_identity_id, "REJECTED", reason[:200])
            conn.execute("COMMIT")
            return result.rowcount == 1
        finally:
            conn.close()

    def revoke(self, approval_id: str, reviewer_identity_id: str, reason: str) -> bool:
        """Atomically revoke a pending/approved approval. Caller must authenticate reviewer."""
        if not reviewer_identity_id or not reason or not reason.strip():
            return False
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE"); self._expire(conn, approval_id)
            result = conn.execute("UPDATE approvals SET status='REVOKED', revoked_at=?, revoked_by_identity_id=?, revocation_reason=? WHERE approval_id=? AND status IN ('PENDING','APPROVED')", (_iso(_now()), reviewer_identity_id, reason.strip()[:200], approval_id))
            if result.rowcount == 1:
                self._record_event(conn, approval_id, reviewer_identity_id, "REVOKED", reason.strip()[:200])
            conn.execute("COMMIT")
            return result.rowcount == 1
        finally:
            conn.close()

    def consume(self, approval_id: str, requester_identity_id: str, tool_name: str, request_digest: str, policy_version: str) -> bool:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE"); self._expire(conn, approval_id)
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            valid = bool(row and row["status"] == "APPROVED" and row["requester_identity_id"] == requester_identity_id and row["tool_name"] == tool_name and row["request_digest"] == request_digest and row["policy_version"] == policy_version)
            if not valid:
                conn.execute("ROLLBACK"); return False
            result = conn.execute("UPDATE approvals SET status='CONSUMED', consumed_at=? WHERE approval_id=? AND status='APPROVED'", (_iso(_now()), approval_id))
            if result.rowcount == 1:
                self._record_event(conn, approval_id, requester_identity_id, "CONSUMED")
            conn.execute("COMMIT")
            return result.rowcount == 1
        finally:
            conn.close()

    def list(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("UPDATE approvals SET status='EXPIRED' WHERE status IN ('PENDING','APPROVED') AND expires_at<=?", (_iso(_now()),))
            rows = [dict(row) for row in conn.execute("SELECT * FROM approvals ORDER BY created_at")]
            conn.execute("COMMIT")
            return rows
        finally:
            conn.close()

    def events(self, approval_id: str) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute("SELECT * FROM approval_events WHERE approval_id=? ORDER BY timestamp", (approval_id,))]
        finally:
            conn.close()

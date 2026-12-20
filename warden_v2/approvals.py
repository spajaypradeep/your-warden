"""Request-bound, single-use approval state managed in SQLite transactions."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


class ApprovalStore:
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
            conn.execute("""CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY, requester_identity_id TEXT NOT NULL,
                tool_name TEXT NOT NULL, request_digest TEXT NOT NULL, policy_version TEXT NOT NULL,
                created_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL,
                approver_identity_id TEXT, consumed_at TEXT, rejection_reason TEXT)""")
        finally:
            conn.close()

    def create(self, requester_identity_id: str, tool_name: str, request_digest: str,
               policy_version: str, ttl_seconds: int = 300) -> str:
        if ttl_seconds <= 0:
            raise ValueError("Approval TTL must be positive.")
        approval_id = f"apr_{uuid.uuid4().hex}"
        now = _now()
        conn = self._connect()
        try:
            conn.execute("INSERT INTO approvals VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (approval_id, requester_identity_id, tool_name, request_digest, policy_version,
                          _iso(now), _iso(now + timedelta(seconds=ttl_seconds)), "PENDING", None, None, None))
        finally:
            conn.close()
        return approval_id

    def approve(self, approval_id: str, approver_identity_id: str, requester_identity_id: str) -> bool:
        """Only a different trusted identity may approve; expired records cannot be approved."""
        if approver_identity_id == requester_identity_id:
            return False
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            if not row or row["status"] != "PENDING" or row["expires_at"] <= _iso(_now()):
                conn.execute("ROLLBACK")
                return False
            result = conn.execute("UPDATE approvals SET status='APPROVED', approver_identity_id=? WHERE approval_id=? AND status='PENDING'",
                                  (approver_identity_id, approval_id))
            conn.execute("COMMIT")
            return result.rowcount == 1
        finally:
            conn.close()

    def reject(self, approval_id: str, approver_identity_id: str, reason: str = "Rejected by reviewer") -> bool:
        conn = self._connect()
        try:
            result = conn.execute("UPDATE approvals SET status='REJECTED', approver_identity_id=?, rejection_reason=? WHERE approval_id=? AND status='PENDING'",
                                  (approver_identity_id, reason[:200], approval_id))
            return result.rowcount == 1
        finally:
            conn.close()

    def consume(self, approval_id: str, requester_identity_id: str, tool_name: str,
                request_digest: str, policy_version: str) -> bool:
        """Atomically consume only a currently approved, exact, unexpired request."""
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            valid = bool(row and row["status"] == "APPROVED" and row["expires_at"] > _iso(_now())
                         and row["requester_identity_id"] == requester_identity_id and row["tool_name"] == tool_name
                         and row["request_digest"] == request_digest and row["policy_version"] == policy_version)
            if not valid:
                conn.execute("ROLLBACK")
                return False
            result = conn.execute("UPDATE approvals SET status='CONSUMED', consumed_at=? WHERE approval_id=? AND status='APPROVED'",
                                  (_iso(_now()), approval_id))
            conn.execute("COMMIT")
            return result.rowcount == 1
        finally:
            conn.close()

    def list(self) -> list[dict[str, str | None]]:
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute("SELECT * FROM approvals ORDER BY created_at")]
        finally:
            conn.close()

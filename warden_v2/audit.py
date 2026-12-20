"""SQLite audit trail with a SHA-256 hash chain and safe, bounded metadata.

The chain makes accidental or unsophisticated modification detectable. It is
not tamper-proof: a local administrator can rewrite both database rows and
subsequent hashes. Callers must provide summaries rather than raw tool input.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

SCHEMA_VERSION = 2
_SENSITIVE_PARTS = ("secret", "token", "password", "credential", "authorization", "payload", "content", "document", "body")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AuditStoreError(RuntimeError):
    """Audit persistence was unavailable; a protected action should fail closed."""


def _safe_value(value: Any, key: str = "") -> Any:
    """Bound metadata so an error path cannot accidentally preserve request data."""
    if any(part in key.lower() for part in _SENSITIVE_PARTS):
        return "[redacted]"
    if isinstance(value, Mapping):
        return {str(item_key)[:80]: _safe_value(item_value, str(item_key)) for item_key, item_value in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe_value(item) for item in value[:25]]
    if isinstance(value, str):
        return value[:500]
    if value is None or isinstance(value, (int, float, bool)):
        return value
    return str(value)[:500]


class AuditStore:
    """Append-only-by-convention local evidence store.

    ``source_event_id`` makes outbox projections idempotent. A projector can
    retry after a crash between recording an audit event and acknowledging the
    source event without duplicating the hash-chain record.
    """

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
            conn.execute("CREATE TABLE IF NOT EXISTS audit_schema (version INTEGER NOT NULL)")
            if conn.execute("SELECT version FROM audit_schema LIMIT 1").fetchone() is None:
                conn.execute("INSERT INTO audit_schema VALUES (1)")
            conn.execute("""CREATE TABLE IF NOT EXISTS audit_events (
                event_id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, session_id TEXT NOT NULL,
                identity_id TEXT NOT NULL, tool_name TEXT NOT NULL, decision TEXT NOT NULL,
                rule_id TEXT NOT NULL, explanation TEXT NOT NULL, approval_id TEXT,
                execution_status TEXT NOT NULL, request_digest TEXT NOT NULL,
                prev_hash TEXT NOT NULL, event_hash TEXT NOT NULL, metadata_json TEXT NOT NULL,
                source_event_id TEXT, correlation_id TEXT)""")
            columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(audit_events)")}
            if "source_event_id" not in columns:
                conn.execute("ALTER TABLE audit_events ADD COLUMN source_event_id TEXT")
            if "correlation_id" not in columns:
                conn.execute("ALTER TABLE audit_events ADD COLUMN correlation_id TEXT")
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_audit_source_event ON audit_events(source_event_id) WHERE source_event_id IS NOT NULL")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_events(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_approval ON audit_events(approval_id)")
            conn.execute("UPDATE audit_schema SET version=?", (SCHEMA_VERSION,))
        finally:
            conn.close()

    def schema_version(self) -> int:
        conn = self._connect()
        try:
            return int(conn.execute("SELECT version FROM audit_schema LIMIT 1").fetchone()[0])
        finally:
            conn.close()

    def record(
        self,
        *,
        session_id: str,
        identity_id: str,
        tool_name: str,
        decision: str,
        rule_id: str,
        explanation: str,
        approval_id: str | None,
        execution_status: str,
        request_digest: str,
        metadata: Mapping[str, Any] | None = None,
        source_event_id: str | None = None,
        correlation_id: str | None = None,
    ) -> str:
        """Append an event or return the prior idempotent event for ``source_event_id``."""
        event_id, timestamp = f"evt_{uuid.uuid4().hex}", _utc_now()
        safe_metadata = json.dumps(_safe_value(dict(metadata or {})), sort_keys=True, separators=(",", ":"))
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            if source_event_id:
                existing = conn.execute("SELECT event_id FROM audit_events WHERE source_event_id=?", (source_event_id,)).fetchone()
                if existing:
                    conn.execute("COMMIT")
                    return str(existing[0])
            last = conn.execute("SELECT event_hash FROM audit_events ORDER BY rowid DESC LIMIT 1").fetchone()
            prev_hash = str(last[0]) if last else "0" * 64
            material = "|".join(
                [event_id, timestamp, session_id, identity_id, tool_name, decision, rule_id, explanation,
                 approval_id or "", execution_status, request_digest, prev_hash, safe_metadata,
                 source_event_id or "", correlation_id or ""]
            )
            event_hash = hashlib.sha256(material.encode("utf-8")).hexdigest()
            conn.execute(
                """INSERT INTO audit_events
                   (event_id,timestamp,session_id,identity_id,tool_name,decision,rule_id,explanation,
                    approval_id,execution_status,request_digest,prev_hash,event_hash,metadata_json,
                    source_event_id,correlation_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (event_id, timestamp, session_id, identity_id, tool_name, decision, rule_id, explanation,
                 approval_id, execution_status, request_digest, prev_hash, event_hash, safe_metadata,
                 source_event_id, correlation_id),
            )
            conn.execute("COMMIT")
            return event_id
        except sqlite3.Error as exc:
            self._rollback(conn)
            raise AuditStoreError("Local audit storage is unavailable.") from exc
        finally:
            conn.close()

    def list_events(
        self, *, limit: int = 100, offset: int = 0, approval_id: str | None = None,
        decision: str | None = None, tool_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return bounded, oldest-first evidence records without raw tool content."""
        limit = min(max(int(limit), 1), 500)
        offset = max(int(offset), 0)
        clauses, values = [], []
        for column, value in (("approval_id", approval_id), ("decision", decision), ("tool_name", tool_name)):
            if value:
                clauses.append(f"{column}=?")
                values.append(value)
        query = "SELECT * FROM audit_events"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY rowid LIMIT ? OFFSET ?"
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute(query, (*values, limit, offset))]
        finally:
            conn.close()

    def count_events(self) -> int:
        conn = self._connect()
        try:
            return int(conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])
        finally:
            conn.close()

    def summary(self) -> dict[str, Any]:
        conn = self._connect()
        try:
            by_decision = {str(row[0]): int(row[1]) for row in conn.execute("SELECT decision, COUNT(*) FROM audit_events GROUP BY decision")}
            return {"event_count": int(conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]), "by_decision": by_decision, "chain_valid": self.verify_chain()}
        finally:
            conn.close()

    @staticmethod
    def _material(event: Mapping[str, Any], previous: str) -> str:
        return "|".join(
            [str(event[key] or "") for key in (
                "event_id", "timestamp", "session_id", "identity_id", "tool_name", "decision", "rule_id",
                "explanation", "approval_id", "execution_status", "request_digest",
            )] + [previous, str(event["metadata_json"]), str(event.get("source_event_id") or ""), str(event.get("correlation_id") or "")]
        )

    def verify_chain(self) -> bool:
        conn = self._connect()
        try:
            events = [dict(row) for row in conn.execute("SELECT * FROM audit_events ORDER BY rowid")]
        finally:
            conn.close()
        previous = "0" * 64
        for event in events:
            if event["prev_hash"] != previous or hashlib.sha256(self._material(event, previous).encode("utf-8")).hexdigest() != event["event_hash"]:
                return False
            previous = str(event["event_hash"])
        return True

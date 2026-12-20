"""SQLite audit trail with a SHA-256 hash chain and sensitive-data minimisation."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AuditStore:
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
            conn.execute("""CREATE TABLE IF NOT EXISTS audit_events (
                event_id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, session_id TEXT NOT NULL,
                identity_id TEXT NOT NULL, tool_name TEXT NOT NULL, decision TEXT NOT NULL,
                rule_id TEXT NOT NULL, explanation TEXT NOT NULL, approval_id TEXT,
                execution_status TEXT NOT NULL, request_digest TEXT NOT NULL,
                prev_hash TEXT NOT NULL, event_hash TEXT NOT NULL, metadata_json TEXT NOT NULL)""")
        finally:
            conn.close()

    def record(self, *, session_id: str, identity_id: str, tool_name: str, decision: str,
               rule_id: str, explanation: str, approval_id: str | None,
               execution_status: str, request_digest: str, metadata: Mapping[str, Any] | None = None) -> str:
        """Persist only safe metadata. Callers must never put raw arguments/body here."""
        event_id, timestamp = f"evt_{uuid.uuid4().hex}", _utc_now()
        safe_metadata = json.dumps(dict(metadata or {}), sort_keys=True, separators=(",", ":"))
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            last = conn.execute("SELECT event_hash FROM audit_events ORDER BY rowid DESC LIMIT 1").fetchone()
            prev_hash = last[0] if last else "0" * 64
            material = "|".join([event_id, timestamp, session_id, identity_id, tool_name, decision, rule_id,
                                   explanation, approval_id or "", execution_status, request_digest, prev_hash, safe_metadata])
            event_hash = hashlib.sha256(material.encode("utf-8")).hexdigest()
            conn.execute("INSERT INTO audit_events VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (event_id, timestamp, session_id, identity_id, tool_name, decision, rule_id,
                          explanation, approval_id, execution_status, request_digest, prev_hash, event_hash, safe_metadata))
            conn.execute("COMMIT")
        finally:
            conn.close()
        return event_id

    def list_events(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute("SELECT * FROM audit_events ORDER BY rowid")]
        finally:
            conn.close()

    def verify_chain(self) -> bool:
        previous = "0" * 64
        for event in self.list_events():
            material = "|".join([event[k] or "" for k in ("event_id", "timestamp", "session_id", "identity_id", "tool_name", "decision", "rule_id", "explanation", "approval_id", "execution_status", "request_digest")]
                                + [previous, event["metadata_json"]])
            if event["prev_hash"] != previous or hashlib.sha256(material.encode("utf-8")).hexdigest() != event["event_hash"]:
                return False
            previous = event["event_hash"]
        return True

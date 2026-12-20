"""Comparable Phase 4 local lifecycle benchmark. No durability controls are disabled."""

from __future__ import annotations

import asyncio
import json
import os
import platform
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path

from mcp_phase4_client import run_phase4_client
from warden_v2.models import ToolRequest
from warden_v2.phase4_runtime import open_phase4_runtime
from warden_v2.validation import validate_request

N, MCP_N = 100, 10


def summary(values: list[int]) -> dict:
    ms = sorted(value / 1_000_000 for value in values)
    return {"median_ms": round(statistics.median(ms), 4), "p95_ms": round(ms[int((len(ms)-1)*.95)], 4), "iterations": len(ms)}


def timed(count, fn):
    values = []
    for _ in range(count):
        start = time.perf_counter_ns(); fn(); values.append(time.perf_counter_ns() - start)
    return summary(values)


async def mcp_timing(state, token):
    values = []
    for _ in range(MCP_N):
        start = time.perf_counter_ns(); result = await run_phase4_client(state, token); values.append(time.perf_counter_ns()-start)
        if result["response"].get("execution_status") != "EXECUTED": raise RuntimeError("MCP benchmark failure")
    return summary(values)


def main():
    with tempfile.TemporaryDirectory(prefix="your-warden-phase4-bench-") as temp:
        state = Path(temp); gateway, credentials, _service = open_phase4_runtime(state)
        _cid, token = credentials.provision("phase4-agent", 600); session = credentials.authenticate(token, "benchmark")
        request = ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"})
        validated = validate_request(session.identity, request)
        db = state / "connection_benchmark.sqlite3"; sqlite3.connect(db).close()
        def transaction():
            conn = sqlite3.connect(db, isolation_level=None)
            try: conn.execute("BEGIN IMMEDIATE"); conn.execute("SELECT 1"); conn.execute("COMMIT")
            finally: conn.close()
        report = {"environment": {"python": platform.python_version(), "platform": platform.platform(), "cpu_count": os.cpu_count()},
                  "policy_evaluation": timed(N, lambda: gateway.policy.evaluate(session.identity, validated)),
                  "file_validation": timed(N, lambda: validate_request(session.identity, request)),
                  "database_connect_close": timed(N, lambda: (lambda c: c.close())(sqlite3.connect(db))),
                  "database_transaction": timed(N, transaction),
                  "audit_record": timed(N, lambda: gateway.audit.record(session_id="bench", identity_id="bench", tool_name="bench", decision="ALLOW", rule_id="bench", explanation="benchmark", approval_id=None, execution_status="NOT_EXECUTED", request_digest="bench", metadata={"safe": True})),
                  "gateway_capability_resource_read": timed(N, lambda: gateway.handle(session, request)),
                  "mcp_phase4_process_lifecycle": asyncio.run(mcp_timing(state, token))}
        print(json.dumps(report, indent=2))


if __name__ == "__main__": main()

"""Reproducible local benchmark for Your Warden; not a production performance claim."""

from __future__ import annotations

import asyncio
import json
import os
import platform
import statistics
import tempfile
import time
import tracemalloc
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from warden_v2.models import ToolRequest
from warden_v2.real_runtime import open_real_runtime
from warden_v2.validation import validate_request


ITERATIONS = 100
MCP_ITERATIONS = 20


def percentile95(samples: list[float]) -> float:
    ordered = sorted(samples)
    return ordered[max(0, min(len(ordered) - 1, int((len(ordered) - 1) * 0.95)))]


def milliseconds(samples: list[int]) -> dict[str, float]:
    values = [sample / 1_000_000 for sample in samples]
    return {"median_ms": round(statistics.median(values), 4), "p95_ms": round(percentile95(values), 4), "iterations": len(values)}


async def mcp_samples(state_dir: Path, token: str) -> list[int]:
    environment = dict(os.environ)
    environment.update({"YOUR_WARDEN_STATE_DIR": str(state_dir), "YOUR_WARDEN_REQUEST_TOKEN": token})
    params = StdioServerParameters(command=os.sys.executable, args=[str(Path(__file__).with_name("mcp_real_server.py"))], cwd=str(Path(__file__).parent), env=environment)
    timings: list[int] = []
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            for index in range(MCP_ITERATIONS):
                start = time.perf_counter_ns()
                response = await session.call_tool("read_synthetic_document", {"session_id": f"benchmark-{index}", "workspace": "phase3-workspace", "relative_path": "approved_document.txt"})
                timings.append(time.perf_counter_ns() - start)
                if response.structuredContent.get("execution_status") != "EXECUTED":
                    raise RuntimeError("Benchmark MCP request did not execute successfully.")
    return timings


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="your-warden-benchmark-") as temp:
        state = Path(temp)
        gateway, credentials, _workspace = open_real_runtime(state)
        _credential_id, token = credentials.provision("phase3-agent", ttl_seconds=600)
        session = credentials.authenticate(token, "benchmark-session")
        request = ToolRequest("filesystem.read", {"workspace": "phase3-workspace", "relative_path": "approved_document.txt"})
        validated = validate_request(session.identity, request)
        tracemalloc.start()
        policy_timings, gateway_timings, audit_timings = [], [], []
        for _ in range(ITERATIONS):
            start = time.perf_counter_ns()
            gateway.policy.evaluate(session.identity, validated)
            policy_timings.append(time.perf_counter_ns() - start)
        for _ in range(ITERATIONS):
            start = time.perf_counter_ns()
            gateway.handle(session, request)
            gateway_timings.append(time.perf_counter_ns() - start)
        for index in range(ITERATIONS):
            start = time.perf_counter_ns()
            gateway.audit.record(session_id="benchmark", identity_id="benchmark", tool_name="benchmark",
                                 decision="ALLOW", rule_id="benchmark", explanation="benchmark", approval_id=None,
                                 execution_status="NOT_EXECUTED", request_digest=f"digest-{index}", metadata={"benchmark": True})
            audit_timings.append(time.perf_counter_ns() - start)
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        mcp_timings = asyncio.run(mcp_samples(state, token))
        report = {
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation(),
                            "platform": platform.platform(), "cpu_count": os.cpu_count(), "iterations": ITERATIONS,
                            "mcp_iterations": MCP_ITERATIONS},
            "policy_evaluation": milliseconds(policy_timings),
            "gateway_filesystem_read": milliseconds(gateway_timings),
            "sqlite_audit_record": milliseconds(audit_timings),
            "mcp_stdio_filesystem_read": milliseconds(mcp_timings),
            "tracemalloc": {"current_bytes": current, "peak_bytes": peak},
        }
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

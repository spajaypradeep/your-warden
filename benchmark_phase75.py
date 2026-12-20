"""Reproducible local measurements for Phase 7.5; synthetic inputs only."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import tempfile
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from warden_v2.api import create_app
from warden_v2.models import ToolRequest
from warden_v2.phase4_runtime import open_phase4_runtime
from warden_v2.phase7_runtime import open_phase7_runtime
from warden_v2.reporting import write_html
from warden_v2.requirements import load_builtin_profile
from warden_v2.runtime import build_runtime
from warden_v2.validation import validate_request
from warden_v2.verification import run_verification


def measure(name: str, operation, samples: int, warmup: int = 3) -> dict[str, object]:
    for _ in range(warmup):
        operation()
    values = []
    for _ in range(samples):
        start = time.perf_counter_ns()
        operation()
        values.append((time.perf_counter_ns() - start) / 1_000_000)
    values.sort()
    return {"name": name, "samples": samples, "warmup": warmup, "median_ms": round(statistics.median(values), 3), "p95_ms": round(values[max(0, min(len(values) - 1, int(len(values) * 0.95) - 1))], 3), "min_ms": round(values[0], 3), "max_ms": round(values[-1], 3)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("performance-phase75.json"))
    parser.add_argument("--samples", type=int, default=20)
    args = parser.parse_args()
    samples = max(3, min(args.samples, 100))
    measurements: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="your-warden-phase75-benchmark-") as temporary:
        root = Path(temporary)
        gateway, identities = build_runtime(root / "core")
        session = identities.authenticate("student-agent-key", "benchmark")
        request = ToolRequest("filesystem.read", {"workspace": "student-workspace", "relative_path": "permitted_note.txt"})
        validated = validate_request(session.identity, request)
        measurements.append(measure("policy_evaluation", lambda: gateway.policy.evaluate(session.identity, validated), samples))
        counter = [0]
        def audit_record():
            counter[0] += 1
            gateway.audit.record(session_id="benchmark", identity_id="agent-student", tool_name="benchmark", decision="ALLOW", rule_id="benchmark", explanation="Synthetic measurement", approval_id=None, execution_status="NOT_EXECUTED", request_digest=f"benchmark-{counter[0]}")
        measurements.append(measure("audit_recording", audit_record, samples))

        phase4, credentials, service = open_phase4_runtime(root / "phase4")
        _id, token = credentials.provision("phase4-agent")
        phase4_session = credentials.authenticate(token, "benchmark")
        read_counter = [0]
        def protected_read():
            read_counter[0] += 1
            phase4.handle(phase4_session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"}))
        measurements.append(measure("capability_validation_and_protected_read", protected_read, samples, 1))

        phase7, phase7_credentials, process_service = open_phase7_runtime(root / "phase7")
        try:
            _id, token = phase7_credentials.provision("phase4-agent")
            phase7_session = phase7_credentials.authenticate(token, "benchmark")
            measurements.append(measure("interprocess_protected_read", lambda: phase7.handle(phase7_session, ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": "approved.txt"})), samples, 1))
        finally:
            process_service.stop()

        profile = load_builtin_profile("individual-developer")
        run_holder = [run_verification(profile)]
        measurements.append(measure("verification_profile_execution", lambda: run_holder.__setitem__(0, run_verification(profile)), 3, 0))
        measurements.append(measure("html_report_generation", lambda: write_html(run_holder[0], root / "report.html"), samples))
        client = TestClient(create_app(root / "api"))
        measurements.append(measure("dashboard_api_health", lambda: client.get("/api/v1/health"), samples))
        tracemalloc.start()
        _ = run_verification(profile)
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    result = {"timestamp": datetime.now(timezone.utc).isoformat(), "environment": {"python": platform.python_version(), "platform": platform.platform(), "samples": samples, "warmup": "three except expensive one-off operations", "scope": "temporary synthetic fixtures; no network, personal files, Docker runtime, or paid APIs"}, "measurements": measurements, "peak_tracemalloc_bytes_during_one_verification": peak, "limitations": ["Wall-clock results vary with Windows scheduling, antivirus, filesystem and CPU load.", "p95 is meaningful only for the repeated local operation samples, not a production load test.", "No comparison is made to prior phases because workloads differ.", "This benchmark measures prototype code, not Docker or OS identity isolation."]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()

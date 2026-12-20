"""Repeatable internal Docker demonstration; it never mounts protected files."""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

BASE = "http://warden-gateway:8081"
CLIENT = os.environ.get("YOUR_WARDEN_DEMO_CLIENT_TOKEN", "synthetic-client-only")
REVIEWER = os.environ.get("YOUR_WARDEN_DEMO_REVIEWER_TOKEN", "synthetic-reviewer-only")


def call(path: str, payload: dict | None = None, reviewer: bool = False) -> dict:
    raw = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(BASE + path, data=raw, method="POST" if payload is not None else "GET", headers={"Authorization": f"Bearer {REVIEWER if reviewer else CLIENT}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read())


def ready() -> None:
    for _ in range(40):
        try:
            if call("/health").get("status") == "ready":
                return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("Gateway did not become ready.")


def main() -> None:
    scenario = os.environ.get("YOUR_WARDEN_DEMO_SCENARIO", "full")
    ready()
    if scenario == "unavailable":
        response = call("/v1/demo/read", {"relative_path": "approved.txt"})
        print(json.dumps({"scenario": scenario, "execution_status": response.get("execution_status"), "explanation": response.get("explanation")}, sort_keys=True))
        raise SystemExit(0 if response.get("execution_status") == "FAILED" else 1)
    allowed = call("/v1/demo/read", {"relative_path": "approved.txt"})
    denied = call("/v1/demo/read", {"relative_path": "../outside.txt"})
    waiting = call("/v1/demo/read", {"relative_path": "restricted.txt"})
    approved = call("/v1/demo/approve", {"approval_id": waiting["approval_id"]}, reviewer=True)
    executed = call("/v1/demo/read", {"relative_path": "restricted.txt", "approval_id": waiting["approval_id"]})
    audit = call("/v1/demo/audit", reviewer=True)
    evidence = {
        "synthetic": True,
        "permitted_read": allowed["execution_status"],
        "denied_path_escape": denied["execution_status"],
        "denied_extra_execution": denied["protected_adapter_execution_count"] != allowed["protected_adapter_execution_count"],
        "approval_granted": approved["approved"],
        "approved_read": executed["execution_status"],
        "audit_chain_valid": audit["chain_valid"],
    }
    print(json.dumps(evidence, sort_keys=True))
    expected = evidence["permitted_read"] == "EXECUTED" and evidence["denied_path_escape"] == "NOT_EXECUTED" and not evidence["denied_extra_execution"] and evidence["approval_granted"] and evidence["approved_read"] == "EXECUTED" and evidence["audit_chain_valid"]
    raise SystemExit(0 if expected else 1)


if __name__ == "__main__":
    main()

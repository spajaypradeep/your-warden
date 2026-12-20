"""Synthetic Compose gateway: policy/approval/capability path, no host mounts."""
from __future__ import annotations

import json
import os
import secrets
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from warden_v2.approvals import ApprovalStore
from warden_v2.audit import AuditStore
from warden_v2.capabilities import CapabilityAuthority
from warden_v2.config import load_policy
from warden_v2.gateway import EnforcementGateway
from warden_v2.http_resource_adapter import InternalResourceHttpAdapter
from warden_v2.models import Identity, ToolRequest, TrustedSession

CONTROL = Path("/control")
STATE = Path("/var/lib/your-warden")
CLIENT_TOKEN = os.environ.get("YOUR_WARDEN_DEMO_CLIENT_TOKEN", "synthetic-client-only")
REVIEWER_TOKEN = os.environ.get("YOUR_WARDEN_DEMO_REVIEWER_TOKEN", "synthetic-reviewer-only")
SERVICE_TOKEN = secrets.token_urlsafe(32)


def main() -> None:
    CONTROL.mkdir(parents=True, exist_ok=True)
    STATE.mkdir(parents=True, exist_ok=True)
    authority = CapabilityAuthority(CONTROL / "gateway-private.pem")
    (CONTROL / "service-public.pem").write_bytes(authority.public_key_pem)
    (CONTROL / "service.token").write_text(SERVICE_TOKEN, encoding="utf-8")
    for path in (CONTROL / "gateway-private.pem", CONTROL / "service-public.pem", CONTROL / "service.token"):
        try:
            path.chmod(0o600)
        except OSError:
            pass
    identity = Identity("phase4-agent", "student", workspaces={"protected-workspace": "resource-service-owned"})
    reviewer = Identity("phase4-reviewer", "reviewer", can_request=False, can_approve=True)
    policy = load_policy(Path("/opt/your-warden/policies/phase4_protected_resource.yaml"))
    adapter = InternalResourceHttpAdapter("http://warden-resource:8080", SERVICE_TOKEN)
    gateway = EnforcementGateway(policy, ApprovalStore(STATE / "approvals.sqlite3"), AuditStore(STATE / "audit.sqlite3"), adapter, capability_authority=authority)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            return

        def send_json(self, status: int, payload: dict) -> None:
            raw = json.dumps(payload, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def authorised(self, reviewer_required: bool = False) -> bool:
            expected = REVIEWER_TOKEN if reviewer_required else CLIENT_TOKEN
            return secrets.compare_digest(self.headers.get("Authorization", ""), f"Bearer {expected}")

        def read_body(self) -> dict | None:
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8"))
            except Exception:
                return None
            return body if isinstance(body, dict) else None

        @staticmethod
        def result_payload(result) -> dict:
            return {
                "request_id": result.request_id,
                "decision": result.decision.effect.value,
                "rule_id": result.decision.rule_id,
                "execution_status": result.execution_status.value,
                "explanation": result.explanation,
                "approval_id": result.approval_id,
                "audit_event_id": result.audit_event_id,
                "protected_adapter_execution_count": adapter.execution_counts["protected.filesystem.read"],
                "result": result.result,
            }

        def do_GET(self) -> None:
            if self.path == "/health":
                return self.send_json(200, {"status": "ready", "component": "warden-gateway"})
            if self.path == "/v1/demo/audit":
                if not self.authorised(True):
                    return self.send_json(401, {"error": "reviewer_authentication_required"})
                return self.send_json(200, {"chain_valid": gateway.audit.verify_chain(), "events": gateway.audit.list_events(limit=100)})
            self.send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if self.path == "/v1/demo/read":
                if not self.authorised():
                    return self.send_json(401, {"error": "client_authentication_required"})
                body = self.read_body()
                if body is None or set(body) - {"relative_path", "approval_id"} or not isinstance(body.get("relative_path"), str):
                    return self.send_json(400, {"error": "invalid_request"})
                approval_id = body.get("approval_id")
                if approval_id is not None and not isinstance(approval_id, str):
                    return self.send_json(400, {"error": "invalid_request"})
                result = gateway.handle(TrustedSession("docker-demo-client", identity), ToolRequest("protected.filesystem.read", {"workspace": "protected-workspace", "relative_path": body["relative_path"]}, approval_id))
                return self.send_json(200, self.result_payload(result))
            if self.path == "/v1/demo/approve":
                if not self.authorised(True):
                    return self.send_json(401, {"error": "reviewer_authentication_required"})
                body = self.read_body()
                if body is None or set(body) != {"approval_id"} or not isinstance(body.get("approval_id"), str):
                    return self.send_json(400, {"error": "invalid_request"})
                changed, projection = gateway.approve_approval(body["approval_id"], reviewer.identity_id, "docker-demo-review")
                return self.send_json(200, {"approved": changed, "projection_errors": list(projection.errors)})
            self.send_json(404, {"error": "not_found"})

    ThreadingHTTPServer(("0.0.0.0", 8081), Handler).serve_forever()


if __name__ == "__main__":
    main()

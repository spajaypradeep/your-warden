"""Lifecycle manager and adapter for the Phase 7 child resource-service demo."""

from __future__ import annotations

import json
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Mapping

from .adapters import AdapterError


class ServiceUnavailable(AdapterError):
    """The locally managed protected-resource process is unavailable."""


class ProcessResourceService:
    """Start one localhost-only service over an explicitly supplied workspace.

    The caller owns only a temporary bearer credential and public key file. The
    child independently checks a signed capability before touching its synthetic
    workspace. This is process separation, not a Windows account boundary.
    """

    def __init__(self, base: Path, workspace: Path, public_key: bytes, policy_version: str):
        self.base = base
        self.workspace = workspace
        self.public_key = public_key
        self.policy_version = policy_version
        self.process: subprocess.Popen[bytes] | None = None
        self.token = secrets.token_urlsafe(32)
        self.port: int | None = None

    def start(self, timeout: float = 5.0) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        token_file = self.base / "service.token"
        key_file = self.base / "service-public.pem"
        token_file.write_text(self.token, encoding="utf-8")
        key_file.write_bytes(self.public_key)
        for item in (token_file, key_file):
            try:
                item.chmod(0o600)
            except OSError:
                # Windows chmod does not provide ACL isolation. This is noted in
                # deployment documentation and is not treated as a guarantee.
                pass
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = int(probe.getsockname()[1])
        command = [
            sys.executable, "-m", "warden_v2.resource_service_process",
            "--port", str(self.port), "--workspace", str(self.workspace),
            "--public-key", str(key_file), "--token-file", str(token_file),
            "--state-db", str(self.base / "service.sqlite3"), "--policy-version", self.policy_version,
        ]
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise ServiceUnavailable("Resource service exited during startup.")
            try:
                if self._request("GET", "/health")[0] == 200:
                    return
            except ServiceUnavailable:
                time.sleep(0.05)
        self.stop()
        raise ServiceUnavailable("Resource service readiness timed out.")

    def _request(self, method: str, path: str, payload: Mapping[str, Any] | None = None, timeout: float = 2.0) -> tuple[int, Mapping[str, Any]]:
        if not self.port:
            raise ServiceUnavailable("Resource service is not started.")
        data = json.dumps(dict(payload)).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = json.loads(response.read())
                return int(response.status), body if isinstance(body, Mapping) else {}
        except urllib.error.HTTPError as exc:
            try:
                body = json.loads(exc.read() or b"{}")
            except ValueError:
                body = {}
            return int(exc.code), body if isinstance(body, Mapping) else {}
        except Exception as exc:
            raise ServiceUnavailable("Resource service is unavailable.") from exc

    def read(self, capability: str, correlation_id: str) -> Mapping[str, Any]:
        status, data = self._request("POST", "/v1/read", {"capability": capability, "correlation_id": correlation_id})
        if status != 200 or not isinstance(data.get("result"), Mapping):
            raise AdapterError("Resource service rejected protected request.")
        return dict(data["result"])

    def stop(self) -> None:
        if self.process is None:
            return
        try:
            self._request("POST", "/shutdown", {})
        except ServiceUnavailable:
            pass
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=3)
        finally:
            self.process = None

    def status(self) -> bool:
        return bool(self.process and self.process.poll() is None)


class ProcessResourceServiceAdapter:
    """Gateway-facing proxy that has no workspace path or direct file method."""

    def __init__(self, service: ProcessResourceService):
        self.service = service
        self.execution_counts = {"protected.filesystem.read": 0}

    def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        capability = arguments.get("capability")
        if tool_name != "protected.filesystem.read" or not isinstance(capability, str):
            raise AdapterError("Capability-bearing protected read required.")
        result = self.service.read(capability, str(uuid.uuid4()))
        self.execution_counts[tool_name] += 1
        return result

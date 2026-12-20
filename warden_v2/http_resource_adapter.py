"""Bounded adapter for the Docker demo's internal synthetic resource service.

It is intentionally not a general HTTP tool: the base URL is supplied by the
Compose topology, only one fixed endpoint is used, and it accepts only a
gateway-issued capability. It never reads a caller-supplied URL.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
import uuid
from typing import Any, Mapping

from .adapters import AdapterError


class InternalResourceHttpAdapter:
    def __init__(self, base_url: str, service_token: str):
        if not base_url.startswith("http://"):
            raise ValueError("Internal resource service must use an explicitly configured HTTP URL.")
        self.base_url = base_url.rstrip("/")
        self.service_token = service_token
        self.execution_counts = {"protected.filesystem.read": 0}

    def execute(self, tool_name: str, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        if tool_name != "protected.filesystem.read" or not isinstance(arguments.get("capability"), str):
            raise AdapterError("A capability-bearing protected read is required.")
        payload = json.dumps({"capability": arguments["capability"], "correlation_id": f"docker_{uuid.uuid4().hex}"}).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/read", data=payload, method="POST",
            headers={"Authorization": f"Bearer {self.service_token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                body = json.loads(response.read())
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError) as exc:
            raise AdapterError("Internal resource service rejected or did not complete the protected request.") from exc
        if not isinstance(body, Mapping) or not isinstance(body.get("result"), Mapping):
            raise AdapterError("Internal resource service returned an invalid response.")
        self.execution_counts[tool_name] += 1
        # The gateway never needs to preserve the protected text in audit/API
        # outputs. Return only a bounded execution summary to the demo caller.
        return {"resource_read": "completed", "correlation_id": str(body.get("correlation_id", ""))[:100]}

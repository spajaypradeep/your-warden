"""Regenerate the dashboard contract from the real FastAPI application."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from warden_v2.api import create_app


def main() -> None:
    target = Path(__file__).parent / "docs" / "dashboard" / "openapi.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="your-warden-openapi-") as temporary:
        schema = create_app(temporary).openapi()
    target.write_text(json.dumps(schema, indent=2, sort_keys=True), encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()

"""ASGI entry point. Bind it to 127.0.0.1 only during local development."""

from warden_v2.api import create_app

app = create_app()

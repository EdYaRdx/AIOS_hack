"""FastAPI experiment interface plus a compatibility status/demo handler."""

from .server import build_status_payload, create_app, serve

__all__ = ["build_status_payload", "create_app", "serve"]

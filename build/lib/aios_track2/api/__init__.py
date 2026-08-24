"""Minimal local web interface for status and reproducible demo execution."""

from .server import build_status_payload, serve

__all__ = ["build_status_payload", "serve"]

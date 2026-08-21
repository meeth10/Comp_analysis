"""Backward-compatible database entrypoint for the local SQLite repository."""
from backend.app.core.repository import connect, init_db

__all__ = ["connect", "init_db"]

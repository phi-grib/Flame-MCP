"""Configuration helpers for the Flame MCP server."""

from __future__ import annotations

from flame_mcp.settings import settings


def get_flame_base_url() -> str:
    """Return the configured Flame API base URL."""
    return settings.flame_api_base_url.rstrip("/")


def get_mcp_bind() -> tuple[str, int]:
    """Return (host, port) for the MCP server."""
    return settings.mcp_host, settings.mcp_port

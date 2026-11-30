"""Pydantic-based settings for the Flame MCP server."""

from __future__ import annotations

from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class TransportSettings(BaseSettings):
    """Transport-level configuration."""

    heartbeat_timeout: int = Field(default=30, ge=5, le=300)
    handshake_timeout: int = Field(default=10, ge=3, le=60)

    model_config = {"env_prefix": "FLAME_MCP_TRANSPORT_"}


class Settings(BaseSettings):
    """Root settings for the Flame MCP server."""

    # Flame API connection
    flame_api_base_url: str = Field(
        default="http://127.0.0.1:8000/api/v1",
        description="Base URL of the running Flame REST API",
    )
    flame_api_timeout: float = Field(
        default=30.0,
        description="HTTP timeout (seconds) for Flame API calls",
    )
    flame_api_long_timeout: float = Field(
        default=300.0,
        description="HTTP timeout for long-running operations (build, export)",
    )

    # MCP server
    mcp_host: str = Field(default="127.0.0.1")
    mcp_port: int = Field(default=8004)

    # Request-origin protection (the server has no authentication).
    # Loopback origins/hosts are always accepted; list extra ones as JSON arrays,
    # e.g. FLAME_MCP_ALLOWED_ORIGINS='["https://ide.example.org"]'.
    allowed_origins: List[str] = Field(
        default_factory=list,
        description="Extra browser Origins allowed to call the MCP endpoints",
    )
    allowed_hosts: List[str] = Field(
        default_factory=list,
        description="Extra Host header values accepted (DNS-rebinding protection)",
    )

    # Retry configuration
    retry_attempts: int = Field(default=3, ge=0, le=10)
    retry_base: float = Field(default=0.5, ge=0.1, le=5.0)

    # Polling configuration for async operations
    poll_interval: float = Field(
        default=2.0,
        description="Seconds between polls for async Flame operations",
    )
    poll_max_wait: float = Field(
        default=600.0,
        description="Maximum seconds to wait for async Flame operations",
    )

    # Audit
    audit_enabled: bool = Field(default=True)
    audit_log_file: Optional[str] = Field(default=None)

    # Transport
    transport: TransportSettings = Field(default_factory=TransportSettings)

    model_config = {"env_prefix": "FLAME_MCP_", "env_nested_delimiter": "__"}


settings = Settings()

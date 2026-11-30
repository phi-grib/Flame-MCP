"""Health resource — tools for checking Flame API health."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import object_schema


def register_health_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register health-check tools."""

    # ── check_flame_alive ──
    async def check_flame_alive(params: Dict[str, Any]) -> Any:
        try:
            result = await client.alive()
            return {"status": "alive", "detail": result}
        except Exception as exc:
            return {"status": "unreachable", "error": str(exc)}

    registry.register(
        name="check_flame_alive",
        description="Check if the Flame API server is alive and responding.",
        input_schema=object_schema({}),
        handler=check_flame_alive,
        resource_name="health",
    )

    # ── check_flame_ready ──
    async def check_flame_ready(params: Dict[str, Any]) -> Any:
        try:
            result = await client.ready()
            return {"status": "ready", "detail": result}
        except Exception as exc:
            return {"status": "not_ready", "error": str(exc)}

    registry.register(
        name="check_flame_ready",
        description="Check if the Flame API server is ready to accept requests.",
        input_schema=object_schema({}),
        handler=check_flame_ready,
        resource_name="health",
    )

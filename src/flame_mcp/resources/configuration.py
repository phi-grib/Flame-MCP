"""Configuration resource — tools for Flame system configuration."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import object_schema, string_prop


def register_configuration_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register configuration tools."""

    # ── get_flame_configuration ──
    async def get_flame_configuration(params: Dict[str, Any]) -> Any:
        return await client.get_configuration()

    registry.register(
        name="get_flame_configuration",
        description=(
            "Retrieve the current Flame configuration including repository paths "
            "for models, predictions, and chemical spaces."
        ),
        input_schema=object_schema({}),
        handler=get_flame_configuration,
        resource_name="configuration",
    )

    # ── set_flame_configuration ──
    async def set_flame_configuration(params: Dict[str, Any]) -> Any:
        return await client.set_configuration(params["newpath"])

    registry.register(
        name="set_flame_configuration",
        description="Set the root path for the Flame repository (models, predictions, spaces).",
        input_schema=object_schema(
            {"newpath": string_prop("New root path for the Flame repository")},
            required=["newpath"],
        ),
        handler=set_flame_configuration,
        resource_name="configuration",
    )

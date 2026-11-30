"""Basket resource — tools for managing compound baskets."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import object_schema, string_prop


def register_basket_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register basket management tools."""

    # ── list_baskets ──
    async def list_baskets(params: Dict[str, Any]) -> Any:
        return await client.list_baskets()

    registry.register(
        name="list_baskets",
        description="List all compound baskets in the Flame repository.",
        input_schema=object_schema({}),
        handler=list_baskets,
        resource_name="basket",
    )

    # ── get_basket_item ──
    async def get_basket_item(params: Dict[str, Any]) -> Any:
        return await client.get_basket_item(params["item"])

    registry.register(
        name="get_basket_item",
        description="Retrieve a specific basket item.",
        input_schema=object_schema(
            {"item": string_prop("Basket item identifier")},
            required=["item"],
        ),
        handler=get_basket_item,
        resource_name="basket",
    )

    # ── manage_basket_item ──
    async def manage_basket_item(params: Dict[str, Any]) -> Any:
        return await client.manage_basket_item(
            params["item"], params.get("data")
        )

    registry.register(
        name="manage_basket_item",
        description="Create or update a basket item.",
        input_schema=object_schema(
            {
                "item": string_prop("Basket item identifier"),
                "data": {"type": "object", "description": "Data to associate with the basket item"},
            },
            required=["item"],
        ),
        handler=manage_basket_item,
        resource_name="basket",
    )

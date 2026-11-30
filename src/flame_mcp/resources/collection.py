"""Collection resource — tools for managing model collections (endpoint groups)."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import (
    array_prop,
    object_schema,
    string_prop,
)


def register_collection_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register collection management tools."""

    # ── list_collections ──
    async def list_collections(params: Dict[str, Any]) -> Any:
        return await client.list_collections()

    registry.register(
        name="list_collections",
        description="List all model collections (named groups of endpoints+versions for profiling).",
        input_schema=object_schema({}),
        handler=list_collections,
        resource_name="collection",
    )

    # ── update_collection ──
    async def update_collection(params: Dict[str, Any]) -> Any:
        return await client.update_collection(
            name=params["collection_name"],
            endpoints=params["endpoints"],
            versions=params["versions"],
        )

    registry.register(
        name="update_collection",
        description="Create or update a model collection with a set of endpoints and versions.",
        input_schema=object_schema(
            {
                "collection_name": string_prop("Name of the collection"),
                "endpoints": array_prop("List of model names", {"type": "string"}),
                "versions": array_prop("Corresponding model versions", {"type": "integer"}),
            },
            required=["collection_name", "endpoints", "versions"],
        ),
        handler=update_collection,
        resource_name="collection",
    )

    # ── delete_collection ──
    async def delete_collection(params: Dict[str, Any]) -> Any:
        return await client.delete_collection(params["collection_name"])

    registry.register(
        name="delete_collection",
        description="Delete a model collection.",
        input_schema=object_schema(
            {"collection_name": string_prop("Name of the collection to delete")},
            required=["collection_name"],
        ),
        handler=delete_collection,
        resource_name="collection",
    )

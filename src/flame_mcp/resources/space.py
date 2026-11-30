"""Chemical space resource — tools for managing Flame chemical spaces."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import (
    boolean_prop,
    integer_prop,
    object_schema,
    string_prop,
)


def register_space_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register all chemical space management tools."""

    # ── list_spaces ──
    async def list_spaces(params: Dict[str, Any]) -> Any:
        return await client.list_spaces()

    registry.register(
        name="list_spaces",
        description="List all chemical spaces in the Flame repository.",
        input_schema=object_schema({}),
        handler=list_spaces,
        resource_name="space",
    )

    # ── get_space_info ──
    async def get_space_info(params: Dict[str, Any]) -> Any:
        return await client.get_space_info(params["spacename"])

    registry.register(
        name="get_space_info",
        description="Retrieve summary information about a chemical space.",
        input_schema=object_schema(
            {"spacename": string_prop("Name of the chemical space")},
            required=["spacename"],
        ),
        handler=get_space_info,
        resource_name="space",
    )

    # ── create_space ──
    async def create_space(params: Dict[str, Any]) -> Any:
        return await client.create_space(params["spacename"])

    registry.register(
        name="create_space",
        description="Create a new chemical space in the Flame repository.",
        input_schema=object_schema(
            {"spacename": string_prop("Name for the new chemical space")},
            required=["spacename"],
        ),
        handler=create_space,
        resource_name="space",
    )

    # ── delete_space ──
    async def delete_space(params: Dict[str, Any]) -> Any:
        return await client.delete_space(params["spacename"])

    registry.register(
        name="delete_space",
        description="Permanently delete a chemical space. WARNING: irreversible.",
        input_schema=object_schema(
            {"spacename": string_prop("Name of the space to delete")},
            required=["spacename"],
        ),
        handler=delete_space,
        resource_name="space",
    )

    # ── publish_space ──
    async def publish_space(params: Dict[str, Any]) -> Any:
        return await client.publish_space(params["spacename"])

    registry.register(
        name="publish_space",
        description="Publish the development version of a chemical space, creating a new numbered version.",
        input_schema=object_schema(
            {"spacename": string_prop("Name of the space to publish")},
            required=["spacename"],
        ),
        handler=publish_space,
        resource_name="space",
    )

    # ── get_space_version_info ──
    async def get_space_version_info(params: Dict[str, Any]) -> Any:
        return await client.get_space_version_info(
            params["spacename"], int(params["version"])
        )

    registry.register(
        name="get_space_version_info",
        description="Retrieve information about a specific version of a chemical space.",
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the space"),
                "version": integer_prop("Space version (0 = development)", minimum=0),
            },
            required=["spacename", "version"],
        ),
        handler=get_space_version_info,
        resource_name="space",
    )

    # ── delete_space_version ──
    async def delete_space_version(params: Dict[str, Any]) -> Any:
        return await client.delete_space_version(
            params["spacename"], int(params["version"])
        )

    registry.register(
        name="delete_space_version",
        description="Delete a specific version of a chemical space.",
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the space"),
                "version": integer_prop("Version to delete", minimum=1),
            },
            required=["spacename", "version"],
        ),
        handler=delete_space_version,
        resource_name="space",
    )

    # ── get_space_parameters ──
    async def get_space_parameters(params: Dict[str, Any]) -> Any:
        return await client.get_space_parameters(
            params["spacename"], int(params["version"])
        )

    registry.register(
        name="get_space_parameters",
        description="Retrieve the parameters (descriptors, fingerprints, etc.) used by a chemical space version.",
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the space"),
                "version": integer_prop("Space version", minimum=0),
            },
            required=["spacename", "version"],
        ),
        handler=get_space_parameters,
        resource_name="space",
    )

    # ── build_space ──
    async def build_space(params: Dict[str, Any]) -> Any:
        return await client.build_space(
            spacename=params["spacename"],
            sdf_content=params.get("sdf_content"),
            sdf_filename=params.get("sdf_filename", "training.sdf"),
            parameters=params.get("parameters"),
            incremental=params.get("incremental", False),
        )

    registry.register(
        name="build_space",
        description=(
            "Build a chemical space from a collection of compounds (SDFile). "
            "This creates the fingerprint/descriptor representation for similarity search."
        ),
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the space to build"),
                "sdf_content": string_prop("SDFile content with compounds"),
                "sdf_filename": string_prop("Filename (default: training.sdf)"),
                "parameters": string_prop("Optional JSON/YAML parameters delta"),
                "incremental": boolean_prop("Add compounds to existing space", default=False),
            },
            required=["spacename"],
        ),
        handler=build_space,
        resource_name="space",
    )

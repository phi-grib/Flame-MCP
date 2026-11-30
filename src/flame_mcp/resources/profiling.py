"""Profiling resource — tools for multi-model predictions (profiling)."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import (
    array_prop,
    integer_prop,
    object_schema,
    string_prop,
)


def register_profiling_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register all profiling tools."""

    # ── profile_smiles ──
    async def profile_smiles(params: Dict[str, Any]) -> Any:
        return await client.profile_smiles(
            endpoints=params["endpoints"],
            versions=params["versions"],
            smiles=params["smiles"],
            name=params.get("name"),
            profile_name=params.get("profile_name"),
        )

    registry.register(
        name="profile_smiles",
        description=(
            "Run multiple models on a single SMILES compound. Useful for creating "
            "toxicity profiles across multiple endpoints. Returns a profile ID for polling."
        ),
        input_schema=object_schema(
            {
                "endpoints": array_prop("List of model names to run", {"type": "string"}),
                "versions": array_prop("Corresponding list of model versions", {"type": "integer"}),
                "smiles": string_prop("SMILES string of the compound"),
                "name": string_prop("Optional compound name"),
                "profile_name": string_prop("Optional name for the profile task"),
            },
            required=["endpoints", "versions", "smiles"],
        ),
        handler=profile_smiles,
        resource_name="profiling",
    )

    # ── profile_smiles_list ──
    async def profile_smiles_list(params: Dict[str, Any]) -> Any:
        return await client.profile_smiles_list(
            endpoints=params["endpoints"],
            versions=params["versions"],
            smiles_list=params["smiles_list"],
            name=params.get("name"),
            profile_name=params.get("profile_name"),
        )

    registry.register(
        name="profile_smiles_list",
        description=(
            "Run multiple models on a list of compounds. "
            "Returns a profile ID for polling results."
        ),
        input_schema=object_schema(
            {
                "endpoints": array_prop("List of model names", {"type": "string"}),
                "versions": array_prop("Corresponding model versions", {"type": "integer"}),
                "smiles_list": array_prop(
                    "List of compounds",
                    {"type": "object", "properties": {
                        "smiles": {"type": "string"},
                        "name": {"type": "string"},
                    }, "required": ["smiles"]},
                ),
                "name": string_prop("Optional batch name"),
                "profile_name": string_prop("Optional name for the profile task"),
            },
            required=["endpoints", "versions", "smiles_list"],
        ),
        handler=profile_smiles_list,
        resource_name="profiling",
    )

    # ── profile_sdf ──
    async def profile_sdf(params: Dict[str, Any]) -> Any:
        return await client.profile_sdf(
            endpoints=params["endpoints"],
            versions=params["versions"],
            sdf_content=params["sdf_content"],
            sdf_filename=params.get("sdf_filename", "query.sdf"),
            profile_name=params.get("profile_name"),
        )

    registry.register(
        name="profile_sdf",
        description="Run multiple models on compounds from an SDFile. Returns a profile ID.",
        input_schema=object_schema(
            {
                "endpoints": array_prop("List of model names", {"type": "string"}),
                "versions": array_prop("Corresponding model versions", {"type": "integer"}),
                "sdf_content": string_prop("Full SDFile content as text"),
                "sdf_filename": string_prop("Filename (default: query.sdf)"),
                "profile_name": string_prop("Optional profile name"),
            },
            required=["endpoints", "versions", "sdf_content"],
        ),
        handler=profile_sdf,
        resource_name="profiling",
    )

    # ── list_profiles ──
    async def list_profiles(params: Dict[str, Any]) -> Any:
        return await client.list_profiles()

    registry.register(
        name="list_profiles",
        description="List all profile results in the Flame repository.",
        input_schema=object_schema({}),
        handler=list_profiles,
        resource_name="profiling",
    )

    # ── get_profile_result ──
    async def get_profile_result(params: Dict[str, Any]) -> Any:
        item = int(params.get("item", 0))
        return await client.get_profile_result(params["profile_name"], item)

    registry.register(
        name="get_profile_result",
        description=(
            "Retrieve the result for a specific model from a profile. "
            "Use item=0 for first model, item=1 for second, etc."
        ),
        input_schema=object_schema(
            {
                "profile_name": string_prop("Profile ID returned by profile_smiles"),
                "item": integer_prop("Index of the model result to retrieve (0-based)", minimum=0, default=0),
            },
            required=["profile_name"],
        ),
        handler=get_profile_result,
        resource_name="profiling",
    )

    # ── get_profile_summary ──
    async def get_profile_summary(params: Dict[str, Any]) -> Any:
        return await client.get_profile_summary(params["profile_name"])

    registry.register(
        name="get_profile_summary",
        description=(
            "Retrieve a summary of all model results in a profile, suitable for heatmap visualization. "
            "Includes values, probabilities, confidence intervals for all endpoints."
        ),
        input_schema=object_schema(
            {"profile_name": string_prop("Profile ID")},
            required=["profile_name"],
        ),
        handler=get_profile_summary,
        resource_name="profiling",
    )

    # ── delete_profile ──
    async def delete_profile(params: Dict[str, Any]) -> Any:
        return await client.delete_profile(params["profile_name"])

    registry.register(
        name="delete_profile",
        description="Delete a stored profile result.",
        input_schema=object_schema(
            {"profile_name": string_prop("Profile ID to delete")},
            required=["profile_name"],
        ),
        handler=delete_profile,
        resource_name="profiling",
    )

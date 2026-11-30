"""Search resource — tools for similarity searching within chemical spaces."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import (
    integer_prop,
    number_prop,
    object_schema,
    string_prop,
)


def register_search_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register all search tools."""

    # ── search_similar_smiles ──
    async def search_similar_smiles(params: Dict[str, Any]) -> Any:
        return await client.search_smiles(
            spacename=params["spacename"],
            version=int(params["version"]),
            smiles=params["smiles"],
            name=params.get("name"),
            search_name=params.get("search_name"),
            metric=params.get("metric"),
            numsel=params.get("numsel"),
            cutoff=params.get("cutoff"),
        )

    registry.register(
        name="search_similar_smiles",
        description=(
            "Search for compounds similar to a query SMILES within a chemical space. "
            "Returns a search ID for polling results with get_search_result."
        ),
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the chemical space to search"),
                "version": integer_prop("Space version (0 = development)", minimum=0),
                "smiles": string_prop("SMILES string of the query compound"),
                "name": string_prop("Optional name for the query compound"),
                "search_name": string_prop("Optional name for the search task"),
                "metric": string_prop("Similarity metric to use"),
                "numsel": integer_prop("Maximum number of similar compounds to return"),
                "cutoff": number_prop("Minimum similarity cutoff (0.0–1.0)"),
            },
            required=["spacename", "version", "smiles"],
        ),
        handler=search_similar_smiles,
        resource_name="search",
    )

    # ── search_similar_smarts ──
    async def search_similar_smarts(params: Dict[str, Any]) -> Any:
        return await client.search_smarts(
            spacename=params["spacename"],
            version=int(params["version"]),
            smarts=params["smarts"],
            search_name=params.get("search_name"),
            metric=params.get("metric"),
            numsel=params.get("numsel"),
            cutoff=params.get("cutoff"),
        )

    registry.register(
        name="search_similar_smarts",
        description=(
            "Search for compounds matching a SMARTS substructure pattern within a chemical space. "
            "Returns a search ID for polling."
        ),
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the chemical space"),
                "version": integer_prop("Space version", minimum=0),
                "smarts": string_prop("SMARTS substructure pattern"),
                "search_name": string_prop("Optional name for the search task"),
                "metric": string_prop("Similarity metric"),
                "numsel": integer_prop("Maximum results"),
                "cutoff": number_prop("Minimum similarity cutoff"),
            },
            required=["spacename", "version", "smarts"],
        ),
        handler=search_similar_smarts,
        resource_name="search",
    )

    # ── search_sdf ──
    async def search_sdf(params: Dict[str, Any]) -> Any:
        return await client.search_sdf(
            spacename=params["spacename"],
            version=int(params["version"]),
            sdf_content=params["sdf_content"],
            sdf_filename=params.get("sdf_filename", "query.sdf"),
            search_name=params.get("search_name"),
            metric=params.get("metric"),
            numsel=params.get("numsel"),
            cutoff=params.get("cutoff"),
        )

    registry.register(
        name="search_sdf",
        description="Search for similar compounds using an SDFile as query. Returns a search ID.",
        input_schema=object_schema(
            {
                "spacename": string_prop("Name of the chemical space"),
                "version": integer_prop("Space version", minimum=0),
                "sdf_content": string_prop("SDFile content with query compounds"),
                "sdf_filename": string_prop("Filename (default: query.sdf)"),
                "search_name": string_prop("Optional search name"),
                "metric": string_prop("Similarity metric"),
                "numsel": integer_prop("Maximum results"),
                "cutoff": number_prop("Minimum similarity cutoff"),
            },
            required=["spacename", "version", "sdf_content"],
        ),
        handler=search_sdf,
        resource_name="search",
    )

    # ── get_search_result ──
    async def get_search_result(params: Dict[str, Any]) -> Any:
        return await client.get_search_result(params["search_name"])

    registry.register(
        name="get_search_result",
        description=(
            "Retrieve the results of a similarity search. If still running, returns 'waiting'. "
            "Results include distances, compound names, SMILES, and IDs."
        ),
        input_schema=object_schema(
            {"search_name": string_prop("Search ID returned by search_similar_smiles or search_sdf")},
            required=["search_name"],
        ),
        handler=get_search_result,
        resource_name="search",
    )

    # ── get_search_result_toxhub ──
    async def get_search_result_toxhub(params: Dict[str, Any]) -> Any:
        return await client.get_search_result_toxhub(params["search_name"])

    registry.register(
        name="get_search_result_toxhub",
        description="Retrieve search results formatted for ToxHub integration (first query molecule only).",
        input_schema=object_schema(
            {"search_name": string_prop("Search ID")},
            required=["search_name"],
        ),
        handler=get_search_result_toxhub,
        resource_name="search",
    )

"""Build resource — tools for building Flame models from training data."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import (
    boolean_prop,
    object_schema,
    string_prop,
)


def register_build_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register model building tools."""

    # ── build_model ──
    async def build_model(params: Dict[str, Any]) -> Any:
        return await client.build_model(
            modelname=params["modelname"],
            sdf_content=params.get("sdf_content"),
            sdf_filename=params.get("sdf_filename", "training.sdf"),
            parameters=params.get("parameters"),
            incremental=params.get("incremental", False),
        )

    registry.register(
        name="build_model",
        description=(
            "Build (train) a model using a training series SDFile and optional parameters delta. "
            "The model must already exist (use create_model first). "
            "Returns a build token for polling status with get_build_status. "
            "This is a long-running, asynchronous operation."
        ),
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model to build"),
                "sdf_content": string_prop(
                    "SDFile content with training compounds (annotated with biological activity)"
                ),
                "sdf_filename": string_prop("Filename (default: training.sdf)"),
                "parameters": string_prop(
                    "Optional JSON parameters delta to customize the build "
                    "(algorithm, descriptors, etc.)"
                ),
                "incremental": boolean_prop(
                    "If true, add compounds to existing training series instead of replacing",
                    default=False,
                ),
            },
            required=["modelname"],
        ),
        handler=build_model,
        resource_name="build",
    )

"""Verification resource — tools for model verification and report signing."""

from __future__ import annotations

from typing import Any, Dict

from flame_mcp.client import FlameAPIClient
from flame_mcp.tools.registry import ToolRegistry
from flame_mcp.tools.schema import (
    integer_prop,
    object_schema,
    string_prop,
)


def register_verification_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register verification tools."""

    # ── get_model_verification ──
    async def get_model_verification(params: Dict[str, Any]) -> Any:
        return await client.get_model_verification(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="get_model_verification",
        description="Retrieve verification information for a specific model version.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=get_model_verification,
        resource_name="verification",
    )

    # ── create_model_verification ──
    async def create_model_verification(params: Dict[str, Any]) -> Any:
        return await client.create_model_verification(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="create_model_verification",
        description="Generate a verification entry for a model version.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=create_model_verification,
        resource_name="verification",
    )

    # ── delete_model_verification ──
    async def delete_model_verification(params: Dict[str, Any]) -> Any:
        return await client.delete_model_verification(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="delete_model_verification",
        description="Delete the verification entry for a model version.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=delete_model_verification,
        resource_name="verification",
    )

    # ── generate_verification_report ──
    async def generate_verification_report(params: Dict[str, Any]) -> Any:
        return await client.generate_verification_report(
            params["verification_name"], params["verificator_name"]
        )

    registry.register(
        name="generate_verification_report",
        description="Generate a verification report for a model.",
        input_schema=object_schema(
            {
                "verification_name": string_prop("Verification identifier"),
                "verificator_name": string_prop("Name of the verificator"),
            },
            required=["verification_name", "verificator_name"],
        ),
        handler=generate_verification_report,
        resource_name="verification",
    )

    # ── sign_verification_report ──
    async def sign_verification_report(params: Dict[str, Any]) -> Any:
        return await client.sign_verification_report(
            params["verificator_name"], params["nreport"]
        )

    registry.register(
        name="sign_verification_report",
        description="Sign a verification report.",
        input_schema=object_schema(
            {
                "verificator_name": string_prop("Name of the verificator"),
                "nreport": string_prop("Report number/identifier"),
            },
            required=["verificator_name", "nreport"],
        ),
        handler=sign_verification_report,
        resource_name="verification",
    )

"""Prediction resource — tools for running and managing predictions."""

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


def register_prediction_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register all prediction tools."""

    # ── predict_smiles ──
    async def predict_smiles(params: Dict[str, Any]) -> Any:
        return await client.predict_smiles(
            modelname=params["modelname"],
            version=int(params["version"]),
            smiles=params["smiles"],
            name=params.get("name"),
            prediction_name=params.get("prediction_name"),
        )

    registry.register(
        name="predict_smiles",
        description=(
            "Predict properties for a single compound using a SMILES string and a specific model/version. "
            "Returns a prediction ID that can be used with get_prediction_result to retrieve results."
        ),
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model to use for prediction"),
                "version": integer_prop("Model version (0 = development)", minimum=0),
                "smiles": string_prop("SMILES string of the compound to predict"),
                "name": string_prop("Optional name for the compound"),
                "prediction_name": string_prop("Optional name for the prediction task"),
            },
            required=["modelname", "version", "smiles"],
        ),
        handler=predict_smiles,
        resource_name="prediction",
    )

    # ── predict_smiles_list ──
    async def predict_smiles_list(params: Dict[str, Any]) -> Any:
        return await client.predict_smiles_list(
            modelname=params["modelname"],
            version=int(params["version"]),
            smiles_list=params["smiles_list"],
            name=params.get("name"),
            prediction_name=params.get("prediction_name"),
        )

    registry.register(
        name="predict_smiles_list",
        description=(
            "Predict properties for multiple compounds using a list of SMILES strings. "
            "Each entry should have 'smiles' and optionally 'name'. "
            "Returns a prediction ID for polling."
        ),
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "smiles_list": array_prop(
                    "List of compounds to predict",
                    {"type": "object", "properties": {
                        "smiles": {"type": "string", "description": "SMILES string"},
                        "name": {"type": "string", "description": "Compound name"},
                    }, "required": ["smiles"]},
                ),
                "name": string_prop("Optional batch name"),
                "prediction_name": string_prop("Optional name for the prediction task"),
            },
            required=["modelname", "version", "smiles_list"],
        ),
        handler=predict_smiles_list,
        resource_name="prediction",
    )

    # ── predict_sdf ──
    async def predict_sdf(params: Dict[str, Any]) -> Any:
        return await client.predict_sdf(
            modelname=params["modelname"],
            version=int(params["version"]),
            sdf_content=params["sdf_content"],
            sdf_filename=params.get("sdf_filename", "query.sdf"),
            prediction_name=params.get("prediction_name"),
        )

    registry.register(
        name="predict_sdf",
        description=(
            "Predict properties using an SDFile (SDF content as text). "
            "For large collections of compounds. Returns a prediction ID."
        ),
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "sdf_content": string_prop("Full SDFile content as text"),
                "sdf_filename": string_prop("Filename for the SDF (default: query.sdf)"),
                "prediction_name": string_prop("Optional name for the prediction task"),
            },
            required=["modelname", "version", "sdf_content"],
        ),
        handler=predict_sdf,
        resource_name="prediction",
    )

    # ── list_predictions ──
    async def list_predictions(params: Dict[str, Any]) -> Any:
        return await client.list_predictions()

    registry.register(
        name="list_predictions",
        description="List all predictions stored in the Flame repository.",
        input_schema=object_schema({}),
        handler=list_predictions,
        resource_name="prediction",
    )

    # ── get_prediction_result ──
    async def get_prediction_result(params: Dict[str, Any]) -> Any:
        return await client.get_prediction_result(params["prediction_name"])

    registry.register(
        name="get_prediction_result",
        description=(
            "Retrieve the results of a prediction. If the prediction is still running, "
            "returns a 'waiting' status. If it failed, returns an 'aborted' status with error message."
        ),
        input_schema=object_schema(
            {"prediction_name": string_prop("Prediction ID returned by predict_smiles/predict_sdf")},
            required=["prediction_name"],
        ),
        handler=get_prediction_result,
        resource_name="prediction",
    )

    # ── delete_prediction ──
    async def delete_prediction(params: Dict[str, Any]) -> Any:
        return await client.delete_prediction(params["prediction_name"])

    registry.register(
        name="delete_prediction",
        description="Delete a stored prediction result.",
        input_schema=object_schema(
            {"prediction_name": string_prop("Name of the prediction to delete")},
            required=["prediction_name"],
        ),
        handler=delete_prediction,
        resource_name="prediction",
    )

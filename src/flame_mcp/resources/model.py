"""Model management resource — tools for listing, creating, publishing, and inspecting Flame models."""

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


def register_model_tools(registry: ToolRegistry, client: FlameAPIClient) -> None:
    """Register all model management tools."""

    # ── list_models ──
    async def list_models(params: Dict[str, Any]) -> Any:
        return await client.list_models()

    registry.register(
        name="list_models",
        description="List all models present in the Flame repository with their versions.",
        input_schema=object_schema({}),
        handler=list_models,
        resource_name="model",
    )

    # ── get_model_info ──
    async def get_model_info(params: Dict[str, Any]) -> Any:
        return await client.get_model_info(params["modelname"])

    registry.register(
        name="get_model_info",
        description="Retrieve summary information about a specific model (development version).",
        input_schema=object_schema(
            {"modelname": string_prop("Name of the model")},
            required=["modelname"],
        ),
        handler=get_model_info,
        resource_name="model",
    )

    # ── create_model ──
    async def create_model(params: Dict[str, Any]) -> Any:
        return await client.create_model(params["modelname"])

    registry.register(
        name="create_model",
        description="Create a new model endpoint in the Flame repository.",
        input_schema=object_schema(
            {"modelname": string_prop("Name for the new model")},
            required=["modelname"],
        ),
        handler=create_model,
        resource_name="model",
    )

    # ── delete_model ──
    async def delete_model(params: Dict[str, Any]) -> Any:
        return await client.delete_model(params["modelname"])

    registry.register(
        name="delete_model",
        description="Permanently delete a model and all its versions from the repository. WARNING: irreversible.",
        input_schema=object_schema(
            {"modelname": string_prop("Name of the model to delete")},
            required=["modelname"],
        ),
        handler=delete_model,
        resource_name="model",
    )

    # ── publish_model ──
    async def publish_model(params: Dict[str, Any]) -> Any:
        return await client.publish_model(params["modelname"])

    registry.register(
        name="publish_model",
        description="Publish the current development version of a model, creating a new numbered version.",
        input_schema=object_schema(
            {"modelname": string_prop("Name of the model to publish")},
            required=["modelname"],
        ),
        handler=publish_model,
        resource_name="model",
    )

    # ── get_model_version_info ──
    async def get_model_version_info(params: Dict[str, Any]) -> Any:
        return await client.get_model_version_info(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="get_model_version_info",
        description="Retrieve detailed information about a specific version of a model. Version 0 = development.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version number (0 = development)", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=get_model_version_info,
        resource_name="model",
    )

    # ── delete_model_version ──
    async def delete_model_version(params: Dict[str, Any]) -> Any:
        return await client.delete_model_version(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="delete_model_version",
        description="Delete a specific published version of a model.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Version to delete", minimum=1),
            },
            required=["modelname", "version"],
        ),
        handler=delete_model_version,
        resource_name="model",
    )

    # ── get_model_parameters ──
    async def get_model_parameters(params: Dict[str, Any]) -> Any:
        return await client.get_model_parameters(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="get_model_parameters",
        description="Retrieve the modeling parameters (algorithm, descriptors, etc.) used by a model version.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version (0 = development)", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=get_model_parameters,
        resource_name="model",
    )

    # ── get_model_documentation ──
    async def get_model_documentation(params: Dict[str, Any]) -> Any:
        oformat = params.get("oformat", "JSON")
        return await client.get_model_documentation(
            params["modelname"], int(params["version"]), oformat
        )

    registry.register(
        name="get_model_documentation",
        description="Retrieve model documentation (OECD-QMRF format). Supports JSON, YAML, WORD, EXCEL output formats.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "oformat": string_prop(
                    "Output format", enum=["JSON", "YAML", "WORD", "EXCEL"]
                ),
            },
            required=["modelname", "version"],
        ),
        handler=get_model_documentation,
        resource_name="model",
    )

    # ── update_model_documentation ──
    async def update_model_documentation(params: Dict[str, Any]) -> Any:
        oformat = params.get("oformat", "JSON")
        return await client.update_model_documentation(
            params["modelname"],
            int(params["version"]),
            params["documentation"],
            oformat,
        )

    registry.register(
        name="update_model_documentation",
        description="Update model documentation fields (e.g., author, interpretation, institution).",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "documentation": string_prop("Documentation content (JSON or YAML string)"),
                "oformat": string_prop("Format of the documentation content", enum=["JSON", "YAML"]),
            },
            required=["modelname", "version", "documentation"],
        ),
        handler=update_model_documentation,
        resource_name="model",
    )

    # ── update_model_labels ──
    async def update_model_labels(params: Dict[str, Any]) -> Any:
        return await client.update_model_labels(
            params["modelname"], int(params["version"]), params["labels"]
        )

    registry.register(
        name="update_model_labels",
        description="Update model labels/endpoint annotations.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "labels": string_prop("Labels content as JSON string"),
            },
            required=["modelname", "version", "labels"],
        ),
        handler=update_model_labels,
        resource_name="model",
    )

    # ── get_model_validation ──
    async def get_model_validation(params: Dict[str, Any]) -> Any:
        return await client.get_model_validation(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="get_model_validation",
        description="Retrieve model quality and validation metrics (confusion matrix, R², RMSE, etc.).",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=get_model_validation,
        resource_name="model",
    )

    # ── get_training_series ──
    async def get_training_series(params: Dict[str, Any]) -> Any:
        return await client.get_training_series(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="get_training_series",
        description="Download the training series (SDF content) used to build a model version.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=get_training_series,
        resource_name="model",
    )

    # ── export_model ──
    async def export_model(params: Dict[str, Any]) -> Any:
        return await client.export_model(
            params["modelname"], int(params["version"])
        )

    registry.register(
        name="export_model",
        description="Start exporting a model version as a .tgz archive. Returns a temp_dir token for status polling.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version (0 = all versions)", minimum=0),
            },
            required=["modelname", "version"],
        ),
        handler=export_model,
        resource_name="model",
    )

    # ── check_export_status ──
    async def check_export_status(params: Dict[str, Any]) -> Any:
        return await client.check_export_status(
            params["modelname"], int(params["version"]), params["temp_dir"]
        )

    registry.register(
        name="check_export_status",
        description="Check if a model export operation has completed.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "temp_dir": string_prop("Temp directory token returned by export_model"),
            },
            required=["modelname", "version", "temp_dir"],
        ),
        handler=check_export_status,
        resource_name="model",
    )

    # ── refresh_model ──
    async def refresh_model(params: Dict[str, Any]) -> Any:
        return await client.refresh_model(params["modelname"])

    registry.register(
        name="refresh_model",
        description="Rebuild all versions of a model using existing training series and parameters. Long-running operation.",
        input_schema=object_schema(
            {"modelname": string_prop("Name of the model to refresh")},
            required=["modelname"],
        ),
        handler=refresh_model,
        resource_name="model",
    )

    # ── check_refresh_status ──
    async def check_refresh_status(params: Dict[str, Any]) -> Any:
        return await client.check_refresh_status(params["modelname"])

    registry.register(
        name="check_refresh_status",
        description="Check if the model refresh operation has completed.",
        input_schema=object_schema(
            {"modelname": string_prop("Name of the model being refreshed")},
            required=["modelname"],
        ),
        handler=check_refresh_status,
        resource_name="model",
    )

    # ── get_build_status ──
    async def get_build_status(params: Dict[str, Any]) -> Any:
        return await client.get_build_status(params["modelname"], params["token"])

    registry.register(
        name="get_build_status",
        description="Check the status of a model build operation using its build token.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "token": string_prop("Build token returned by build_model"),
            },
            required=["modelname", "token"],
        ),
        handler=get_build_status,
        resource_name="model",
    )

    # ── parameters_to_yaml ──
    async def parameters_to_yaml(params: Dict[str, Any]) -> Any:
        delta = params.get("parameters", "*")
        return await client.parameters_to_yaml(
            params["modelname"], int(params["version"]), delta
        )

    registry.register(
        name="parameters_to_yaml",
        description="Convert model parameters to YAML format, optionally applying a delta. Use '*' to get current params as YAML.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "parameters": string_prop("JSON delta to apply before YAML conversion (use '*' for no delta)"),
            },
            required=["modelname", "version"],
        ),
        handler=parameters_to_yaml,
        resource_name="model",
    )

    # ── yaml_to_parameters ──
    async def yaml_to_parameters(params: Dict[str, Any]) -> Any:
        return await client.yaml_to_parameters(
            params["modelname"], int(params["version"]), params["parameters"]
        )

    registry.register(
        name="yaml_to_parameters",
        description="Apply a YAML delta to model parameters and return the updated parameters as JSON.",
        input_schema=object_schema(
            {
                "modelname": string_prop("Name of the model"),
                "version": integer_prop("Model version", minimum=0),
                "parameters": string_prop("YAML string with parameter delta"),
            },
            required=["modelname", "version", "parameters"],
        ),
        handler=yaml_to_parameters,
        resource_name="model",
    )

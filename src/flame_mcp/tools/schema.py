"""JSON Schema helpers for MCP tool definitions."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def string_prop(
    description: str, *, enum: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Create a string property schema."""
    prop: Dict[str, Any] = {"type": "string", "description": description}
    if enum:
        prop["enum"] = enum
    return prop


def integer_prop(
    description: str,
    *,
    minimum: Optional[int] = None,
    default: Optional[int] = None,
) -> Dict[str, Any]:
    """Create an integer property schema."""
    prop: Dict[str, Any] = {"type": "integer", "description": description}
    if minimum is not None:
        prop["minimum"] = minimum
    if default is not None:
        prop["default"] = default
    return prop


def number_prop(
    description: str,
    *,
    minimum: Optional[float] = None,
    default: Optional[float] = None,
) -> Dict[str, Any]:
    """Create a number property schema."""
    prop: Dict[str, Any] = {"type": "number", "description": description}
    if minimum is not None:
        prop["minimum"] = minimum
    if default is not None:
        prop["default"] = default
    return prop


def boolean_prop(
    description: str, *, default: Optional[bool] = None
) -> Dict[str, Any]:
    """Create a boolean property schema."""
    prop: Dict[str, Any] = {"type": "boolean", "description": description}
    if default is not None:
        prop["default"] = default
    return prop


def array_prop(
    description: str, items: Dict[str, Any]
) -> Dict[str, Any]:
    """Create an array property schema."""
    return {"type": "array", "description": description, "items": items}


def object_schema(
    properties: Dict[str, Any],
    required: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Create a JSON Schema object."""
    schema: Dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema

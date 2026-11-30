"""Tool registry for the Flame MCP server.

Each resource registers its tools here. The registry provides
discovery (list_definitions) and dispatch (get_registration).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable, Dict, Iterator, List, Optional

_READ_ONLY_PREFIXES = ("get_", "list_", "check_")
# Operations that delete or overwrite existing state (build replaces the
# development version unless incremental; refresh rebuilds every version).
_DESTRUCTIVE_PREFIXES = ("delete_", "set_", "refresh_", "update_", "build_")
# Conversions computed server-side without persisting anything.
_READ_ONLY_TOOLS = {"parameters_to_yaml", "yaml_to_parameters"}


def default_annotations(name: str, resource_name: str) -> Dict[str, Any]:
    """MCP behaviour hints derived from the tool name.

    Clients use ``readOnlyHint``/``destructiveHint`` to decide when to ask the
    user for confirmation, so mutating Flame operations must not look read-only.
    """
    read_only = name.startswith(_READ_ONLY_PREFIXES) or name in _READ_ONLY_TOOLS
    hints: Dict[str, Any] = {
        "readOnlyHint": read_only,
        "openWorldHint": False,
        "resource": resource_name,
    }
    if not read_only:
        hints["destructiveHint"] = name.startswith(_DESTRUCTIVE_PREFIXES)
    return hints


@dataclass
class ToolRegistration:
    """A single registered MCP tool."""

    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable[..., Awaitable[Any]]
    annotations: Dict[str, Any] = field(default_factory=dict)
    resource_name: str = ""


class ToolRegistry:
    """Central registry of all MCP tools exposed by the Flame MCP server."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolRegistration] = {}

    def register(
        self,
        name: str,
        description: str,
        input_schema: Dict[str, Any],
        handler: Callable[..., Awaitable[Any]],
        *,
        resource_name: str = "",
        annotations: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Register a tool."""
        self._tools[name] = ToolRegistration(
            name=name,
            description=description,
            input_schema=input_schema,
            handler=handler,
            resource_name=resource_name,
            annotations=annotations or default_annotations(name, resource_name),
        )

    def get(self, name: str) -> ToolRegistration:
        """Get a tool registration by name."""
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not registered")
        return self._tools[name]

    def has(self, name: str) -> bool:
        """Check if a tool is registered."""
        return name in self._tools

    def list_definitions(self) -> List[Dict[str, Any]]:
        """Return MCP-compliant tool definitions for all registered tools."""
        return [
            {
                "name": reg.name,
                "title": reg.name,
                "description": reg.description,
                "inputSchema": reg.input_schema,
                "annotations": reg.annotations,
            }
            for reg in self._tools.values()
        ]

    def __iter__(self) -> Iterator[ToolRegistration]:
        return iter(self._tools.values())

    def __len__(self) -> int:
        return len(self._tools)

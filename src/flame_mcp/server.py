"""Core MCP server for the Flame QSAR framework.

Wires together the FlameAPIClient, ToolRegistry, and all resource modules
to provide a complete MCP server exposing Flame functionality to LLM agents.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flame_mcp import audit
from flame_mcp.client import FlameAPIClient, FlameAPIError
from flame_mcp.settings import settings
from flame_mcp.tools.registry import ToolRegistry


class MCPServer:
    """Model Context Protocol (MCP) server for the Flame QSAR framework.

    Exposes the full Flame API surface as MCP tools, enabling LLM agents
    to build, manage, and use QSAR predictive models.
    """

    def __init__(
        self,
        flame_base_url: Optional[str] = None,
        *,
        transport_options: Optional[Dict[str, Any]] = None,
    ):
        self.client = FlameAPIClient(base_url=flame_base_url)
        self.transport_options = self._resolve_transport_options(transport_options)
        self._sessions: Dict[str, Dict[str, Any]] = {}

        # Initialize tool registry and register all resources
        self.tool_registry = ToolRegistry()
        self._register_all_resources()

    def _register_all_resources(self) -> None:
        """Register tools from all resource modules."""
        from flame_mcp.resources.basket import register_basket_tools
        from flame_mcp.resources.build import register_build_tools
        from flame_mcp.resources.collection import register_collection_tools
        from flame_mcp.resources.configuration import register_configuration_tools
        from flame_mcp.resources.health import register_health_tools
        from flame_mcp.resources.model import register_model_tools
        from flame_mcp.resources.prediction import register_prediction_tools
        from flame_mcp.resources.profiling import register_profiling_tools
        from flame_mcp.resources.search import register_search_tools
        from flame_mcp.resources.space import register_space_tools
        from flame_mcp.resources.verification import register_verification_tools

        register_model_tools(self.tool_registry, self.client)
        register_prediction_tools(self.tool_registry, self.client)
        register_profiling_tools(self.tool_registry, self.client)
        register_space_tools(self.tool_registry, self.client)
        register_search_tools(self.tool_registry, self.client)
        register_build_tools(self.tool_registry, self.client)
        register_configuration_tools(self.tool_registry, self.client)
        register_collection_tools(self.tool_registry, self.client)
        register_basket_tools(self.tool_registry, self.client)
        register_verification_tools(self.tool_registry, self.client)
        register_health_tools(self.tool_registry, self.client)

    # ──────────────────────────────────────────────
    # MCP Protocol Methods
    # ──────────────────────────────────────────────

    def get_server_info(self) -> Dict[str, str]:
        """Return MCP server metadata for handshake responses."""
        return {
            "name": "flame-mcp",
            "title": "Flame QSAR MCP Server",
            "version": self._resolve_version(),
        }

    def get_transport_options(self) -> Dict[str, Any]:
        """Expose transport configuration."""
        return dict(self.transport_options)

    def list_tools(
        self, *, cursor: Optional[str] = None, limit: Optional[int] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """Return MCP-compliant tool definitions with optional pagination."""
        tools = self.tool_registry.list_definitions()
        start = self._decode_cursor(cursor)
        end = start + limit if limit and limit > 0 else None
        page = tools[start:end]
        next_cursor: Optional[str] = None
        if end is not None and end < len(tools):
            next_cursor = str(end)
        return page, next_cursor

    def list_resources(
        self, *, cursor: Optional[str] = None, limit: Optional[int] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """Return MCP-compliant resource descriptors."""
        # Group tools by resource_name for discovery
        resource_names: Dict[str, int] = {}
        for reg in self.tool_registry:
            rn = reg.resource_name or "general"
            resource_names[rn] = resource_names.get(rn, 0) + 1

        resources = [
            {
                "uri": f"resource://{name}",
                "name": name,
                "title": f"Flame {name.replace('_', ' ').title()} Resource",
                "description": f"Provides {count} tools for Flame {name} operations.",
                "mimeType": "application/json",
                "annotations": {"audience": ["assistant"], "resource": name},
            }
            for name, count in resource_names.items()
        ]
        start = self._decode_cursor(cursor)
        end = start + limit if limit and limit > 0 else None
        page = resources[start:end]
        next_cursor: Optional[str] = None
        if end is not None and end < len(resources):
            next_cursor = str(end)
        return page, next_cursor

    async def call_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        *,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute a tool and return MCP-formatted response."""
        start = time.perf_counter()
        correlation_id = context.get("correlationId") if context else None
        session_id = context.get("sessionId") if context else None

        try:
            registration = self.tool_registry.get(tool_name)
        except KeyError:
            self._emit_audit(
                tool_name=tool_name,
                status="not_found",
                duration_ms=(time.perf_counter() - start) * 1000,
                correlation_id=correlation_id,
                session_id=session_id,
                params=parameters,
            )
            raise ValueError(f"Unknown tool: {tool_name}")

        try:
            payload = await registration.handler(parameters or {})
            structured = self._to_serializable(payload)

            result: Dict[str, Any] = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(structured, indent=2, default=str),
                    }
                ],
            }
            if structured is not None:
                if isinstance(structured, dict):
                    result["structuredContent"] = structured
                else:
                    result["structuredContent"] = {"data": structured}

            self._emit_audit(
                tool_name=tool_name,
                status="success",
                duration_ms=(time.perf_counter() - start) * 1000,
                correlation_id=correlation_id,
                session_id=session_id,
                resource_name=registration.resource_name,
                params=parameters,
            )
            return result

        except FlameAPIError as exc:
            self._emit_audit(
                tool_name=tool_name,
                status="error",
                duration_ms=(time.perf_counter() - start) * 1000,
                correlation_id=correlation_id,
                session_id=session_id,
                resource_name=registration.resource_name,
                params=parameters,
                error=str(exc),
                error_code=exc.status,
            )
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Flame API error: {exc}",
                        "annotations": {"audience": ["assistant"]},
                    }
                ],
                "structuredContent": {
                    "message": str(exc),
                    "status": exc.status,
                    "detail": exc.detail,
                    "data": None,
                },
                "isError": True,
            }

        except (ValueError, KeyError, TypeError) as exc:
            message = (
                f"Missing required argument: {exc}"
                if isinstance(exc, KeyError)
                else f"Invalid arguments: {exc}"
            )
            self._emit_audit(
                tool_name=tool_name,
                status="invalid_params",
                duration_ms=(time.perf_counter() - start) * 1000,
                correlation_id=correlation_id,
                session_id=session_id,
                resource_name=registration.resource_name,
                params=parameters,
                error=message,
            )
            return {
                "content": [{"type": "text", "text": message}],
                "structuredContent": {"message": message, "data": None},
                "isError": True,
            }

        except Exception as exc:
            self._emit_audit(
                tool_name=tool_name,
                status="error",
                duration_ms=(time.perf_counter() - start) * 1000,
                correlation_id=correlation_id,
                session_id=session_id,
                resource_name=registration.resource_name,
                params=parameters,
                error=str(exc),
            )
            raise

    # ──────────────────────────────────────────────
    # Session Management
    # ──────────────────────────────────────────────

    def register_session(
        self,
        session_id: str,
        *,
        client_capabilities: Dict[str, Any],
        client_info: Optional[Dict[str, Any]] = None,
        negotiated_capabilities: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Track active session metadata."""
        self._sessions[session_id] = {
            "createdAt": datetime.now(tz=timezone.utc).isoformat(),
            "clientCapabilities": client_capabilities,
            "negotiatedCapabilities": negotiated_capabilities or {},
            "clientInfo": client_info or {},
            "lastActivity": datetime.now(tz=timezone.utc).isoformat(),
            "status": "active",
        }

    def update_session_activity(self, session_id: str) -> None:
        if session_id in self._sessions:
            self._sessions[session_id]["lastActivity"] = datetime.now(
                tz=timezone.utc
            ).isoformat()

    def unregister_session(
        self, session_id: str, *, reason: Optional[str] = None
    ) -> None:
        if session_id in self._sessions:
            session = self._sessions[session_id]
            session["closedAt"] = datetime.now(tz=timezone.utc).isoformat()
            if reason:
                session["closeReason"] = reason
            session["status"] = "closed"

    # ──────────────────────────────────────────────
    # Cleanup
    # ──────────────────────────────────────────────

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self.client.close()

    # ──────────────────────────────────────────────
    # Internal Helpers
    # ──────────────────────────────────────────────

    @staticmethod
    def _resolve_version() -> str:
        pyproject_path = Path(__file__).resolve().parents[2] / "pyproject.toml"
        if pyproject_path.exists():
            match = re.search(
                r'^version\s*=\s*"(?P<version>[^"]+)"',
                pyproject_path.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
            if match:
                return match.group("version")
        return os.environ.get("FLAME_MCP_VERSION", "0.0.0-dev")

    @staticmethod
    def _resolve_transport_options(
        override: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        options = {
            "heartbeat_timeout": settings.transport.heartbeat_timeout,
            "handshake_timeout": settings.transport.handshake_timeout,
        }
        if override:
            for key, value in override.items():
                if key in options and isinstance(value, (int, float)):
                    options[key] = int(value)
        return options

    @staticmethod
    def _decode_cursor(cursor: Optional[str]) -> int:
        if cursor is None:
            return 0
        try:
            return max(0, int(cursor))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _to_serializable(value: Any) -> Any:
        """Convert a value to a JSON-serializable form."""
        if value is None:
            return None
        if isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, dict):
            return {k: MCPServer._to_serializable(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [MCPServer._to_serializable(v) for v in value]
        if isinstance(value, datetime):
            return value.isoformat()
        # Fallback: try str
        return str(value)

    @staticmethod
    def _emit_audit(
        *,
        tool_name: str,
        status: str,
        duration_ms: float,
        correlation_id: Optional[str] = None,
        session_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        error_code: Optional[int] = None,
    ) -> None:
        event: Dict[str, Any] = {
            "type": "tool_execution",
            "tool": tool_name,
            "status": status,
            "duration_ms": round(duration_ms, 3),
        }
        if correlation_id:
            event["correlation_id"] = correlation_id
        if session_id:
            event["session_id"] = session_id
        if resource_name:
            event["resource"] = resource_name
        if params is not None:
            try:
                event["params"] = json.loads(json.dumps(params, default=str))
            except Exception:
                event["params"] = str(params)
        if error:
            event["error"] = error
        if error_code is not None:
            event["error_code"] = error_code
        audit.emit(event)

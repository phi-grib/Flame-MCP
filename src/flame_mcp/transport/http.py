"""HTTP/SSE transport for the Flame MCP server.

Provides HTTP-based MCP communication matching the Antigravity IDE expectations:
- GET /mcp  → discovery probe (server info + capabilities)
- POST /mcp → JSON-RPC MCP endpoint
- OAuth discovery placeholder endpoints
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse

from flame_mcp.server import MCPServer
from flame_mcp.transport.common import (
    INTERNAL_ERROR,
    INVALID_PARAMS,
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    PARSE_ERROR,
    make_jsonrpc_error,
    make_jsonrpc_response,
)

logger = logging.getLogger("flame_mcp.transport.http")

JSONRPC_VERSION = "2.0"
PRIMARY_PROTOCOL_VERSION = "2025-06-18"
SUPPORTED_PROTOCOL_VERSIONS = ["2025-06-18", "2025-03-26", "2024-11-05"]

HTTP_SERVER_CAPABILITIES: Dict[str, Any] = {
    "tools": {"enabled": True},
    "resources": {"enabled": True},
    "logging": {"enabled": False},
    "prompts": {"enabled": True},
}

router = APIRouter()


def _get_mcp_server(request: Request) -> MCPServer:
    """Get MCP server from app state."""
    server = getattr(request.app.state, "mcp_server", None)
    if server is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MCP server unavailable",
        )
    return server


# ──────────────────────────────────────────────
# Discovery probe (GET /mcp)
# ──────────────────────────────────────────────


@router.get("/mcp")
async def mcp_probe(request: Request) -> Response:
    """Lightweight probe endpoint for MCP clients performing HTTP GET discovery."""
    server = _get_mcp_server(request)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "serverInfo": server.get_server_info(),
            "protocolVersion": PRIMARY_PROTOCOL_VERSION,
            "supportedProtocolVersions": SUPPORTED_PROTOCOL_VERSIONS,
            "capabilities": HTTP_SERVER_CAPABILITIES,
        },
    )


# ──────────────────────────────────────────────
# OAuth discovery placeholder
# ──────────────────────────────────────────────


@router.get("/.well-known/oauth-authorization-server")
@router.get("/mcp/.well-known/oauth-authorization-server")
@router.get("/.well-known/oauth-authorization-server/mcp")
async def oauth_discovery_placeholder() -> Response:
    """Handle OAuth discovery probes from MCP clients."""
    return JSONResponse(status_code=status.HTTP_200_OK, content={})


# ──────────────────────────────────────────────
# JSON-RPC MCP endpoint (POST /mcp)
# ──────────────────────────────────────────────


@router.post("/mcp")
async def mcp_endpoint(request: Request) -> Response:
    """Handle MCP JSON-RPC requests over HTTP POST."""
    server = _get_mcp_server(request)

    try:
        payload = await request.json()
    except Exception as exc:
        logger.debug("Failed to parse JSON body: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=make_jsonrpc_error(None, PARSE_ERROR, "Parse error: invalid JSON"),
        )

    if not isinstance(payload, dict):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=make_jsonrpc_error(
                None, INVALID_REQUEST, "Request body must be a JSON object."
            ),
        )

    request_id = payload.get("id")
    method = payload.get("method")
    params = payload.get("params") or {}
    jsonrpc_version = payload.get("jsonrpc")

    if jsonrpc_version != JSONRPC_VERSION:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=make_jsonrpc_error(
                request_id, INVALID_REQUEST, "Invalid JSON-RPC version."
            ),
        )

    if not isinstance(method, str):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=make_jsonrpc_error(
                request_id, INVALID_REQUEST, "Method must be a string."
            ),
        )

    try:
        result = await _dispatch_method(
            server=server,
            method=method,
            params=params,
            request=request,
            request_id=request_id,
        )
    except HTTPException:
        raise
    except ValueError as exc:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=make_jsonrpc_error(request_id, INVALID_PARAMS, str(exc)),
        )
    except KeyError as exc:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=make_jsonrpc_error(request_id, INVALID_PARAMS, f"Missing required parameter: {exc}"),
        )
    except LookupError as exc:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=make_jsonrpc_error(request_id, METHOD_NOT_FOUND, str(exc)),
        )
    except Exception as exc:
        logger.exception("Unhandled MCP error")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=make_jsonrpc_error(
                request_id, INTERNAL_ERROR, "Internal server error", data=str(exc)
            ),
        )

    if request_id is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    response_content = make_jsonrpc_response(request_id, result)
    headers = {}
    if isinstance(result, dict) and "sessionId" in result:
        headers["Mcp-Session-Id"] = result["sessionId"]

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=response_content,
        headers=headers,
    )


async def _dispatch_method(
    *,
    server: MCPServer,
    method: str,
    params: Dict[str, Any],
    request: Request,
    request_id: Any,
) -> Any:
    """Route JSON-RPC methods to handlers."""
    method = method.lower()

    if method == "initialize":
        return _handle_initialize(server, params)

    if method in {"initialized", "notifications/initialized"}:
        return {}

    if method.startswith("notifications/"):
        return {}

    if method == "shutdown":
        return {}

    if method in {"tools.list", "tools/list", "mcp/tool.list", "mcp/tool/list"}:
        return _handle_tools_list(server, params)

    if method in {
        "resources.list",
        "resources/list",
        "mcp/resource.list",
        "mcp/resource/list",
    }:
        return _handle_resources_list(server, params)

    if method in {"resources/templates/list", "resources.templates.list"}:
        return {"resourceTemplates": []}

    if method in {"prompts/list", "prompts.list", "mcp/prompt.list", "mcp/prompt/list"}:
        return {"prompts": []}

    if method in {"tools.call", "tools/call", "mcp/tool.call", "mcp/tool/call"}:
        return await _handle_tools_call(server, params, request)

    if method == "ping":
        return {}

    raise LookupError(f"Method not found: {method}")


def _handle_initialize(server: MCPServer, params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle MCP initialize handshake."""
    protocol_version = params.get("protocolVersion") or PRIMARY_PROTOCOL_VERSION
    session_id = str(uuid4())

    return {
        "protocolVersion": protocol_version,
        "capabilities": HTTP_SERVER_CAPABILITIES,
        "serverInfo": server.get_server_info(),
        "sessionId": session_id,
    }


def _handle_tools_list(server: MCPServer, params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle tools/list request."""
    cursor = params.get("cursor")
    limit = params.get("limit")
    limit_value: Optional[int] = None
    if isinstance(limit, (int, float)):
        limit_value = int(limit)
        if limit_value <= 0:
            limit_value = None

    tools, next_cursor = server.list_tools(cursor=cursor, limit=limit_value)
    return {"tools": tools, "nextCursor": next_cursor}


def _handle_resources_list(
    server: MCPServer, params: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle resources/list request."""
    cursor = params.get("cursor")
    limit = params.get("limit")
    limit_value: Optional[int] = None
    if isinstance(limit, (int, float)):
        limit_value = int(limit)
        if limit_value <= 0:
            limit_value = None

    resources, next_cursor = server.list_resources(cursor=cursor, limit=limit_value)
    return {"resources": resources, "nextCursor": next_cursor}


async def _handle_tools_call(
    server: MCPServer, params: Dict[str, Any], request: Request
) -> Any:
    """Handle tools/call request."""
    tool_name = params.get("name")
    if not tool_name:
        raise ValueError("Missing tool 'name'")

    # Support both 'arguments' and 'parameters' keys
    arguments = params.get("arguments") or params.get("parameters") or {}
    session_id = request.headers.get("x-mcp-session-id") or str(uuid4())
    context = {"sessionId": session_id}

    return await server.call_tool(tool_name, arguments, context=context)

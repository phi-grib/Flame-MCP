"""WebSocket + HTTP transport for the Flame MCP server.

Provides a FastAPI application with:
- GET /mcp       → MCP discovery probe (IDE uses this)
- POST /mcp      → MCP JSON-RPC over HTTP
- WS /mcp/ws     → MCP JSON-RPC over WebSocket
- GET /healthz   → Liveness probe
- GET /readyz    → Readiness probe
"""

from __future__ import annotations

import json
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from flame_mcp.server import MCPServer
from flame_mcp.settings import settings
from flame_mcp.transport.security import OriginGuardMiddleware, allowed_hosts
from flame_mcp.transport.common import (
    INTERNAL_ERROR,
    INVALID_PARAMS,
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    PARSE_ERROR,
    make_jsonrpc_error,
    make_jsonrpc_response,
)

logger = logging.getLogger("flame_mcp.transport.websocket")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: create and tear down the MCP server."""
    server = MCPServer()
    app.state.mcp_server = server
    logger.info(
        "Flame MCP server started — %d tools registered",
        len(server.tool_registry),
    )
    yield
    if server:
        await server.close()
    app.state.mcp_server = None
    logger.info("Flame MCP server stopped")


app = FastAPI(
    title="Flame MCP Server",
    description="MCP server for the Flame QSAR predictive modeling framework",
    version="0.1.0",
    lifespan=lifespan,
)

# The server is unauthenticated: never answer cross-origin browser requests
# with a wildcard CORS policy.  CORS is only enabled for explicitly allowed
# origins, and every request/handshake is checked by OriginGuardMiddleware.
if settings.allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["content-type", "mcp-session-id", "mcp-protocol-version"],
    )
app.add_middleware(OriginGuardMiddleware, extra_origins=settings.allowed_origins)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts())

# Mount HTTP transport router (GET /mcp, POST /mcp, OAuth placeholders)
from flame_mcp.transport.http import router as http_router

app.include_router(http_router)


# ──────────────────────────────────────────────
# Health endpoints
# ──────────────────────────────────────────────


@app.get("/healthz")
async def healthz():
    """Liveness probe."""
    return JSONResponse({"status": "ok", "service": "flame-mcp"})


@app.get("/readyz")
async def readyz():
    """Readiness probe — checks connectivity to Flame API."""
    server: Optional[MCPServer] = getattr(app.state, "mcp_server", None)
    if server is None:
        return JSONResponse(
            {"status": "not_ready", "error": "MCP server not initialized"},
            status_code=503,
        )
    try:
        result = await server.client.alive()
        return JSONResponse(
            {"status": "ready", "flame_api": "reachable", "detail": str(result)}
        )
    except Exception as exc:
        return JSONResponse(
            {"status": "degraded", "flame_api": "unreachable", "error": str(exc)},
            status_code=503,
        )


# ──────────────────────────────────────────────
# WebSocket MCP transport
# ──────────────────────────────────────────────


@app.websocket("/mcp/ws")
async def websocket_mcp(ws: WebSocket):
    """MCP JSON-RPC over WebSocket."""
    await ws.accept()
    server: Optional[MCPServer] = getattr(app.state, "mcp_server", None)
    if server is None:
        await ws.close(code=1011, reason="Server not ready")
        return

    session_id = str(uuid.uuid4())
    logger.info("WebSocket session %s connected", session_id)

    try:
        while True:
            raw = await ws.receive_text()

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send_json(
                    make_jsonrpc_error(None, PARSE_ERROR, "Invalid JSON")
                )
                continue

            response = await _handle_jsonrpc(server, msg, session_id)
            if response is not None:
                await ws.send_json(response)

    except WebSocketDisconnect:
        logger.info("WebSocket session %s disconnected", session_id)
        server.unregister_session(session_id, reason="client_disconnect")
    except Exception as exc:
        logger.exception("WebSocket session %s error: %s", session_id, exc)
        server.unregister_session(session_id, reason=f"error: {exc}")


async def _handle_jsonrpc(
    server: MCPServer, msg: Dict[str, Any], session_id: str
) -> Optional[Dict[str, Any]]:
    """Dispatch a JSON-RPC message to the appropriate MCP method."""
    msg_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params", {})

    if not method:
        return make_jsonrpc_error(msg_id, INVALID_REQUEST, "Missing 'method'")

    try:
        method_lower = method.lower()

        if method_lower == "initialize":
            return _handle_initialize(server, msg_id, params, session_id)

        elif method_lower in {"tools/list", "tools.list"}:
            return _handle_list_tools(server, msg_id, params)

        elif method_lower in {"tools/call", "tools.call"}:
            return await _handle_call_tool(server, msg_id, params, session_id)

        elif method_lower in {"resources/list", "resources.list"}:
            return _handle_list_resources(server, msg_id, params)

        elif method_lower == "ping":
            return make_jsonrpc_response(msg_id, {})

        elif method_lower in {"notifications/initialized", "initialized"}:
            return None

        elif method_lower.startswith("notifications/"):
            return None

        else:
            return make_jsonrpc_error(
                msg_id, METHOD_NOT_FOUND, f"Unknown method: {method}"
            )

    except Exception as exc:
        logger.exception("Error handling method %s: %s", method, exc)
        return make_jsonrpc_error(msg_id, INTERNAL_ERROR, str(exc))


def _handle_initialize(
    server: MCPServer,
    msg_id: Any,
    params: Dict[str, Any],
    session_id: str,
) -> Dict[str, Any]:
    """Handle MCP initialize handshake."""
    client_info = params.get("clientInfo", {})
    client_capabilities = params.get("capabilities", {})

    server.register_session(
        session_id,
        client_capabilities=client_capabilities,
        client_info=client_info,
        negotiated_capabilities={
            "tools": {"listChanged": True},
            "resources": {"listChanged": True},
        },
    )

    return make_jsonrpc_response(
        msg_id,
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {
                "tools": {"listChanged": True},
                "resources": {"listChanged": True},
            },
            "serverInfo": server.get_server_info(),
        },
    )


def _handle_list_tools(
    server: MCPServer, msg_id: Any, params: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle tools/list request."""
    cursor = params.get("cursor")
    tools, next_cursor = server.list_tools(cursor=cursor)
    result: Dict[str, Any] = {"tools": tools}
    if next_cursor:
        result["nextCursor"] = next_cursor
    return make_jsonrpc_response(msg_id, result)


async def _handle_call_tool(
    server: MCPServer,
    msg_id: Any,
    params: Dict[str, Any],
    session_id: str,
) -> Dict[str, Any]:
    """Handle tools/call request."""
    tool_name = params.get("name")
    if not tool_name:
        return make_jsonrpc_error(msg_id, INVALID_PARAMS, "Missing tool 'name'")

    arguments = params.get("arguments") or params.get("parameters") or {}
    context = {"sessionId": session_id}

    try:
        result = await server.call_tool(tool_name, arguments, context=context)
        return make_jsonrpc_response(msg_id, result)
    except ValueError as exc:
        return make_jsonrpc_error(msg_id, INVALID_PARAMS, str(exc))


def _handle_list_resources(
    server: MCPServer, msg_id: Any, params: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle resources/list request."""
    cursor = params.get("cursor")
    resources, next_cursor = server.list_resources(cursor=cursor)
    result: Dict[str, Any] = {"resources": resources}
    if next_cursor:
        result["nextCursor"] = next_cursor
    return make_jsonrpc_response(msg_id, result)

"""Request-origin protections for the HTTP and WebSocket transports.

The server has no authentication and is meant to listen on the loopback
interface.  Loopback alone does not stop a web page opened in the user's
browser from sending cross-origin requests to ``http://127.0.0.1:<port>``, or
from using DNS rebinding to do so.  The MCP transport specification therefore
requires servers to validate the ``Origin`` header.  This module provides:

* ``OriginGuardMiddleware`` -- rejects HTTP requests and WebSocket handshakes
  whose ``Origin`` header is not a loopback origin or explicitly allowed.
  Requests without an ``Origin`` header (non-browser MCP clients) pass.
* ``allowed_hosts()`` -- the ``Host`` header allow-list for Starlette's
  ``TrustedHostMiddleware`` (defence against DNS rebinding).
"""

from __future__ import annotations

import json
from typing import Iterable, List, Set
from urllib.parse import urlsplit

from flame_mcp.settings import settings

LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1", "[::1]")


def allowed_hosts() -> List[str]:
    """Host names accepted in the ``Host`` header."""
    hosts: List[str] = list(LOOPBACK_HOSTS)
    if settings.mcp_host not in ("0.0.0.0", "::", ""):
        hosts.append(settings.mcp_host)
    hosts.extend(settings.allowed_hosts)
    return list(dict.fromkeys(hosts))


def _normalise_origin(origin: str) -> str:
    return origin.strip().rstrip("/").lower()


def _is_loopback_origin(origin: str) -> bool:
    try:
        parts = urlsplit(origin)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and parts.hostname in (
        "127.0.0.1",
        "localhost",
        "::1",
    )


class OriginGuardMiddleware:
    """Pure ASGI middleware enforcing an ``Origin`` allow-list."""

    def __init__(self, app, extra_origins: Iterable[str] = ()) -> None:
        self.app = app
        self.extra: Set[str] = {_normalise_origin(o) for o in extra_origins if o}

    def _allowed(self, origin: str) -> bool:
        if origin.lower() == "null":
            return False
        return _is_loopback_origin(origin) or _normalise_origin(origin) in self.extra

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        origin = None
        for key, value in scope.get("headers", []):
            if key == b"origin":
                origin = value.decode("latin-1")
                break

        if origin is None or self._allowed(origin):
            await self.app(scope, receive, send)
            return

        if scope["type"] == "websocket":
            # Closing before accept makes the server answer the handshake with 403.
            await send({"type": "websocket.close", "code": 1008})
            return

        body = json.dumps({"error": "Origin not allowed"}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 403,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})

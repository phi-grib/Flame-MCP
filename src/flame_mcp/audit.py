"""Structured audit logging for Flame MCP tool executions."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from flame_mcp.settings import settings

_logger = logging.getLogger("flame_mcp.audit")

if not _logger.handlers:
    handler: logging.Handler
    if settings.audit_log_file:
        handler = logging.FileHandler(settings.audit_log_file, encoding="utf-8")
    else:
        handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(handler)
    _logger.setLevel(logging.INFO)


def emit(event: Dict[str, Any]) -> None:
    """Emit a structured audit event as JSON."""
    if not settings.audit_enabled:
        return
    event.setdefault("timestamp", datetime.now(tz=timezone.utc).isoformat())
    try:
        _logger.info(json.dumps(event, default=str))
    except Exception:
        _logger.warning("Failed to serialize audit event: %s", event)

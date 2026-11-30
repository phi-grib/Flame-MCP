#!/bin/bash
# Start the Flame MCP server
# Requires a running Flame API instance (default: http://127.0.0.1:8000)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="${SCRIPT_DIR}/.venv"
LOG="${SCRIPT_DIR}/mcp_server.log"
PORT="${FLAME_MCP_MCP_PORT:-8004}"

# Load .env if present
if [ -f "${SCRIPT_DIR}/.env" ]; then
    set -a
    source "${SCRIPT_DIR}/.env"
    set +a
fi

# Check if server is already running
if curl -s "http://127.0.0.1:${PORT}/healthz" > /dev/null 2>&1; then
    echo "Flame MCP server is already running on port ${PORT}"
    exit 0
fi

# Create venv if missing
if [ ! -d "${VENV}" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "${VENV}"
    "${VENV}/bin/pip" install --quiet --upgrade pip
    "${VENV}/bin/pip" install --quiet -e "${SCRIPT_DIR}"
fi

# Start server
echo "Starting Flame MCP server on port ${PORT}..."
cd "${SCRIPT_DIR}"
"${VENV}/bin/python" -m uvicorn flame_mcp.transport.websocket:app \
    --host 127.0.0.1 --port "${PORT}" \
    > "${LOG}" 2>&1 &

echo $! > "${SCRIPT_DIR}/.mcp_server.pid"
sleep 2

if curl -s "http://127.0.0.1:${PORT}/healthz" > /dev/null 2>&1; then
    echo "✅ Flame MCP server started successfully on http://127.0.0.1:${PORT}"
    echo "   WebSocket: ws://127.0.0.1:${PORT}/mcp/ws"
    echo "   HTTP:      http://127.0.0.1:${PORT}/mcp/"
    echo "   Health:    http://127.0.0.1:${PORT}/healthz"
else
    echo "❌ Failed to start Flame MCP server. Check ${LOG}"
    exit 1
fi

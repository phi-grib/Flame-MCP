"""Basic tests for the Flame MCP server core."""

import pytest
from flame_mcp.server import MCPServer


def test_server_creates():
    """MCPServer can be instantiated without a running Flame API."""
    server = MCPServer()
    assert server is not None


def test_server_info():
    """Server info returns expected fields."""
    server = MCPServer()
    info = server.get_server_info()
    assert info["name"] == "flame-mcp"
    assert "version" in info
    assert "title" in info


def test_list_tools():
    """All tools are registered and list_tools returns them."""
    server = MCPServer()
    tools, cursor = server.list_tools()
    assert len(tools) > 50  # We have 55+ tools
    assert cursor is None  # All fit in one page

    # Check tool structure
    for tool in tools:
        assert "name" in tool
        assert "description" in tool
        assert "inputSchema" in tool


def test_list_resources():
    """Resources are grouped by resource name."""
    server = MCPServer()
    resources, cursor = server.list_resources()
    assert len(resources) >= 10  # We have 11 resource domains

    resource_names = {r["name"] for r in resources}
    assert "model" in resource_names
    assert "prediction" in resource_names
    assert "search" in resource_names
    assert "space" in resource_names
    assert "health" in resource_names


def test_tool_names_unique():
    """All tool names should be unique."""
    server = MCPServer()
    tools, _ = server.list_tools()
    names = [t["name"] for t in tools]
    assert len(names) == len(set(names)), f"Duplicate tool names: {[n for n in names if names.count(n) > 1]}"


def test_pagination():
    """Pagination with limit works."""
    server = MCPServer()
    page1, cursor1 = server.list_tools(limit=5)
    assert len(page1) == 5
    assert cursor1 is not None

    page2, cursor2 = server.list_tools(cursor=cursor1, limit=5)
    assert len(page2) == 5
    assert page1[0]["name"] != page2[0]["name"]

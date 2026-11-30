"""Security regression tests: origin/host checks, path-segment validation, annotations."""

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from flame_mcp.client import FlameAPIClient, _seg
from flame_mcp.server import MCPServer
from flame_mcp.transport.websocket import app

INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}


@pytest.fixture()
def client():
    with TestClient(app, base_url="http://127.0.0.1:8004") as c:
        yield c


def test_non_browser_request_without_origin_is_accepted(client):
    r = client.post("/mcp", json=INIT)
    assert r.status_code == 200
    assert r.json()["result"]["serverInfo"]["name"] == "flame-mcp"


@pytest.mark.parametrize("origin", ["http://127.0.0.1:3000", "http://localhost", "http://[::1]:8080"])
def test_loopback_origins_are_accepted(client, origin):
    assert client.post("/mcp", json=INIT, headers={"Origin": origin}).status_code == 200


@pytest.mark.parametrize("origin", ["https://evil.example", "null", "http://127.0.0.1.evil.example"])
def test_foreign_origins_are_rejected(client, origin):
    r = client.post("/mcp", json=INIT, headers={"Origin": origin})
    assert r.status_code == 403
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}


def test_cors_preflight_is_not_granted(client):
    r = client.options(
        "/mcp",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert r.status_code == 403
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}


def test_foreign_websocket_handshake_is_rejected(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("ws://127.0.0.1:8004/mcp/ws", headers={"Origin": "https://evil.example"}) as ws:
            ws.receive_text()


def test_websocket_without_origin_works(client):
    with client.websocket_connect("ws://127.0.0.1:8004/mcp/ws") as ws:
        ws.send_json(INIT)
        assert ws.receive_json()["result"]["serverInfo"]["name"] == "flame-mcp"


def test_dns_rebinding_host_is_rejected():
    with TestClient(app, base_url="http://attacker.example:8004") as c:
        assert c.post("/mcp", json=INIT).status_code == 400


@pytest.mark.parametrize("good", ["ed_pilot_test", "p0_ed_runtime_smoke_20260921_7C3QK", "Model-1.2", 0, 3])
def test_valid_segments(good):
    assert _seg(good) == str(good)


@pytest.mark.parametrize("bad", ["x/version/1", "..", "a..b", "../etc", "", "_x", "a b", "a%2Fb", "a?x=1", "a#b", "x" * 129])
def test_invalid_segments_raise(bad):
    with pytest.raises(ValueError):
        _seg(bad)


async def test_crafted_name_never_reaches_flame_api():
    calls = []

    def handler(request):
        calls.append(request.url.raw_path)
        return httpx.Response(200, json={})

    flame = FlameAPIClient(base_url="http://flame.test/api/v1")
    flame._client = httpx.AsyncClient(base_url=flame.base_url, transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError):
        await flame.delete_model("victim/version/1")
    await flame.delete_model("victim")
    assert calls == [b"/api/v1/manage/model/victim"]
    await flame.close()


async def test_invalid_name_is_tool_error_not_crash():
    server = MCPServer(flame_base_url="http://127.0.0.1:9")
    result = await server.call_tool("delete_model", {"modelname": "../x"})
    assert result["isError"] is True
    assert "Invalid arguments" in result["content"][0]["text"]
    missing = await server.call_tool("delete_model", {})
    assert missing["isError"] is True and "Missing required argument" in missing["content"][0]["text"]
    await server.close()


def test_tool_annotations():
    tools = {t["name"]: t["annotations"] for t in MCPServer().list_tools()[0]}
    for name in ("list_models", "get_model_validation", "check_flame_ready", "get_prediction_result"):
        assert tools[name]["readOnlyHint"] is True, name
    for name in ("delete_model", "delete_model_version", "set_flame_configuration", "build_model", "refresh_model"):
        assert tools[name]["readOnlyHint"] is False and tools[name]["destructiveHint"] is True, name
    for name in ("predict_smiles", "create_model", "publish_model", "search_similar_smiles"):
        assert tools[name]["readOnlyHint"] is False and tools[name]["destructiveHint"] is False, name

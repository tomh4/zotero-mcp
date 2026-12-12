"""The /health liveness route is reachable without authentication."""

import pytest
from starlette.testclient import TestClient

from zotero_mcp._http_auth import configure_http_auth
from zotero_mcp.server import mcp

TOKEN_ENV = "ZOTERO_MCP_AUTH_TOKEN"
TOKEN = "synthetic-test-secret_0123456789"


@pytest.fixture
def authenticated_mcp(monkeypatch):
    previous = mcp.auth
    monkeypatch.setenv(TOKEN_ENV, TOKEN)
    configure_http_auth(mcp, "0.0.0.0")
    assert mcp.auth is not None
    yield mcp
    mcp.auth = previous


@pytest.mark.parametrize("transport", ["streamable-http", "sse"])
def test_health_returns_200_without_token(authenticated_mcp, transport):
    app = authenticated_mcp.http_app(transport=transport)
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert client.head("/health").status_code == 200


def test_mcp_endpoint_still_requires_token(authenticated_mcp):
    app = authenticated_mcp.http_app(transport="streamable-http")
    with TestClient(app) as client:
        response = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
            headers={"Accept": "application/json, text/event-stream"},
        )
        assert response.status_code == 401

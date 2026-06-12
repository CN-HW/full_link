import pytest
import respx
from httpx import Response

from app.clients.real import RealClient


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak","AK")
    monkeypatch.setattr("app.config.settings.huawei_sk","SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override","https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint","https://iam.test")
    return RealClient()


def _iam():
    respx.post("https://iam.test/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "T"}),
    )


@pytest.mark.asyncio
@respx.mock
async def test_topology_business_search(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/topology/business-search").mock(
        return_value=Response(200, json={"nodes":[{"id":"px-gateway"}],"edges":[]})
    )
    r = await client.topology_business_search(18, 1, 2)
    assert r["nodes"][0]["id"] == "px-gateway"


@pytest.mark.asyncio
@respx.mock
async def test_topology_env_search(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/topology/env-search").mock(
        return_value=Response(200, json={"nodes":[],"edges":[]})
    )
    r = await client.topology_env_search(11, 1, 2)
    assert "edges" in r

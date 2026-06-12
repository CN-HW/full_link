import pytest
import respx
from httpx import Response

from app.clients.real import RealClient


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak", "AK")
    monkeypatch.setattr("app.config.settings.huawei_sk", "SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override", "https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint", "https://iam.test")
    return RealClient()


def _iam():
    respx.post("https://iam.test/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "T"})
    )


@pytest.mark.asyncio
@respx.mock
async def test_get_business_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/business/get-business-list").mock(
        return_value=Response(
            200,
            json={
                "business_list": [
                    {"business_id": 18, "business_name": "Domestic_IT_innovation"},
                ],
            },
        ),
    )
    r = await client.get_business_list()
    assert r["business_list"][0]["business_id"] == 18


@pytest.mark.asyncio
@respx.mock
async def test_get_apps(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/apps/get-apps").mock(
        return_value=Response(200, json={"app_list": [{"app_id": 11, "app_name": "px-common-gateway"}]})
    )
    r = await client.get_apps(business_id=18)
    assert r["app_list"][0]["app_name"] == "px-common-gateway"


@pytest.mark.asyncio
@respx.mock
async def test_get_business_detail(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/business/get-business-detail/18").mock(
        return_value=Response(200, json={"business_id":18,"business_name":"Domestic_IT_innovation"})
    )
    r = await client.get_business_detail(18)
    assert r["business_id"] == 18


@pytest.mark.asyncio
@respx.mock
async def test_get_app_envs(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/envs/get-app-envs").mock(
        return_value=Response(200, json={"env_list":[{"env_id":11,"env_name":"sn-dljyblue-innet"}]})
    )
    r = await client.get_app_envs(11)
    assert r["env_list"][0]["env_id"] == 11


@pytest.mark.asyncio
@respx.mock
async def test_get_topology_trees(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/topology-trees/get-topology-trees").mock(
        return_value=Response(200, json={"nodes":[],"edges":[]})
    )
    r = await client.get_topology_trees(18)
    assert "nodes" in r


@pytest.mark.asyncio
@respx.mock
async def test_get_env_tag_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/tag/get-env-tag-list").mock(
        return_value=Response(200, json={"tag_list":["prod","dev"]})
    )
    r = await client.get_env_tag_list()
    assert "tag_list" in r


@pytest.mark.asyncio
@respx.mock
async def test_get_sub_business_detail(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/sub-business/get-sub-business-detail/8").mock(
        return_value=Response(200, json={"sub_business_id":8})
    )
    r = await client.get_sub_business_detail(8)
    assert r["sub_business_id"] == 8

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
async def test_get_env_monitor_item_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/mainview/get-env-monitor-item-list").mock(
        return_value=Response(200, json={"monitor_items":[{"name":"jvm"}]})
    )
    r = await client.get_env_monitor_item_list(11)
    assert r["monitor_items"][0]["name"] == "jvm"


@pytest.mark.asyncio
@respx.mock
async def test_get_env_instance_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/mainview/get-env-instance-list").mock(
        return_value=Response(200, json={"instances":[{"id":1}]})
    )
    r = await client.get_env_instance_list(11)
    assert r["instances"][0]["id"] == 1


@pytest.mark.asyncio
@respx.mock
async def test_metric_raw_table(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/view/metric/raw-table").mock(
        return_value=Response(200, json={"rows":[{"url":"/x","p95":100}]})
    )
    r = await client.metric_raw_table(18, 11, None, "mysql", 1, 2)
    assert r["rows"][0]["url"] == "/x"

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
async def test_get_alarm_data_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/alarm/data/get-alarm-data-list").mock(
        return_value=Response(200, json={"alarm_list":[{"id":1,"level":"critical"}]})
    )
    r = await client.get_alarm_data_list(18, 1, 2)
    assert r["alarm_list"][0]["level"] == "critical"


@pytest.mark.asyncio
@respx.mock
async def test_get_alarm_notify_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/alarm/data/get-alarm-notify-list").mock(
        return_value=Response(200, json={"notify_list":[]})
    )
    r = await client.get_alarm_notify_list(18)
    assert "notify_list" in r

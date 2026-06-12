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
async def test_transaction_search(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/transaction/search").mock(
        return_value=Response(200, json={"traces":[{"trace_id":"abc"}]})
    )
    r = await client.transaction_search(18, 11, 1, 2)
    assert r["traces"][0]["trace_id"] == "abc"


@pytest.mark.asyncio
@respx.mock
async def test_transaction_detail(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/transaction/detail").mock(
        return_value=Response(200, json={"trace_id":"abc","spans":[]})
    )
    r = await client.transaction_detail(18, "abc")
    assert r["trace_id"] == "abc"


@pytest.mark.asyncio
@respx.mock
async def test_entry_call_search(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/entry-call/search").mock(
        return_value=Response(200, json={"entry_calls":[{"url":"/api/v1/x","call_count":100}]})
    )
    r = await client.entry_call_search(18, 11, 1, 2)
    assert r["entry_calls"][0]["call_count"] == 100


@pytest.mark.asyncio
@respx.mock
async def test_trace_get_events(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/trace/get-trace-events").mock(
        return_value=Response(200, json={"events":[{"span_id":"s1"}]})
    )
    r = await client.trace_get_events("abc")
    assert r["events"][0]["span_id"] == "s1"


@pytest.mark.asyncio
@respx.mock
async def test_trace_topology(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/trace/topology").mock(
        return_value=Response(200, json={"nodes":[],"edges":[]})
    )
    r = await client.trace_topology("abc")
    assert "nodes" in r

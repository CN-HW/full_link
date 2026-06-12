import pytest

from app.clients.mock import MockClient


@pytest.mark.asyncio
async def test_mock_business_list():
    c = MockClient()
    r = await c.get_business_list()
    assert r["business_list"][0]["business_id"] == 18


@pytest.mark.asyncio
async def test_mock_apps():
    c = MockClient()
    r = await c.get_apps(business_id=18)
    assert len(r["app_list"]) >= 10
    assert any(a["app_name"] == "px-common-gateway" for a in r["app_list"])


@pytest.mark.asyncio
async def test_mock_topology():
    c = MockClient()
    r = await c.topology_business_search(18, 0, 0)
    assert len(r["nodes"]) >= 5
    assert any(n["health"] == "err" for n in r["nodes"])


@pytest.mark.asyncio
async def test_mock_alarm():
    c = MockClient()
    r = await c.get_alarm_data_list(18, 0, 0)
    assert len(r["alarm_list"]) == 4
    assert r["alarm_list"][0]["level"] == "critical"


@pytest.mark.asyncio
async def test_mock_trace_events():
    c = MockClient()
    r = await c.trace_get_events("any-id")
    assert len(r["events"]) >= 5


@pytest.mark.asyncio
async def test_mock_unknown_fixture_returns_empty():
    c = MockClient()
    r = await c.trace_topology("nonexistent")
    assert r == {"nodes": [], "edges": []}

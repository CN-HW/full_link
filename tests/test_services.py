import pytest

from app.clients.factory import reset_client


@pytest.fixture(autouse=True)
def use_mock(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "mock")
    reset_client()
    from app.cache import clear_all
    clear_all()
    yield
    reset_client()
    clear_all()


@pytest.mark.asyncio
async def test_global_overview_aggregates():
    from app.services.topology_service import get_global_overview
    r = await get_global_overview(business_id=18)
    assert "kpis" in r
    assert "topology" in r
    assert "alarms" in r
    assert r["kpis"]["app_count"] >= 10
    assert r["kpis"]["alarm_count"] == 3


@pytest.mark.asyncio
async def test_top_traces_for_replay():
    from app.services.trace_service import get_top_traces_for_replay
    r = await get_top_traces_for_replay(business_id=18, env_id=11, top_n=3)
    assert len(r) <= 3
    assert all("spans" in t for t in r)


@pytest.mark.asyncio
async def test_active_alarms_filtered():
    from app.services.alarm_service import list_active_alarms
    r = await list_active_alarms(business_id=18)
    assert all(a["status"] == "firing" for a in r)

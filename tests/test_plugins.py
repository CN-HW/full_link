import pytest

from app.plugins.base import PluginManager, Probe


class FakeProbe(Probe):
    name = "fake"
    display_name = "Fake Probe"

    async def collect(self) -> dict:
        return {"status": "ok", "metric": 42}


class FailingProbe(Probe):
    name = "failing"
    display_name = "Failing Probe"

    async def collect(self) -> dict:
        raise RuntimeError("boom")


@pytest.mark.asyncio
async def test_probe_collect_returns_dict():
    p = FakeProbe()
    r = await p.collect()
    assert r["metric"] == 42


@pytest.mark.asyncio
async def test_manager_collects_all():
    mgr = PluginManager()
    mgr.register(FakeProbe())
    mgr.register(FailingProbe())
    results = await mgr.collect_all()
    assert len(results) == 2
    ok = next(r for r in results if r["name"] == "fake")
    err = next(r for r in results if r["name"] == "failing")
    assert ok["healthy"] is True
    assert ok["data"]["metric"] == 42
    assert err["healthy"] is False
    assert "boom" in err["error"]


@pytest.mark.asyncio
async def test_manager_discover_from_module(monkeypatch):
    """从 app.plugins 包扫描已注册的 ftp_probe 等."""
    monkeypatch.setattr("app.config.settings.plugin_enabled", "ftp_probe")
    from app.config import settings as s
    s.__dict__.pop("plugin_list", None)
    mgr = PluginManager.discover()
    names = [p.name for p in mgr.probes]
    assert "ftp" in names

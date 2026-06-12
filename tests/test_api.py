import pytest
from fastapi.testclient import TestClient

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


def _client():
    from app.main import app
    return TestClient(app)


def test_healthz():
    r = _client().get("/healthz")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"


def test_overview_endpoint():
    r = _client().get("/api/topology/global")
    assert r.status_code == 200
    body = r.json()
    assert body["error"] is None
    assert "kpis" in body["data"]
    assert body["data"]["kpis"]["app_count"] >= 10


def test_apps_endpoint():
    r = _client().get("/api/cmdb/apps?business_id=18")
    body = r.json()
    assert any(a["app_name"] == "px-common-gateway" for a in body["data"])


def test_alarms_endpoint():
    r = _client().get("/api/alarm/list?business_id=18")
    body = r.json()
    assert isinstance(body["data"], list)


def test_traces_search():
    r = _client().get("/api/trace/search?business_id=18&env_id=11")
    assert r.status_code == 200


def test_trace_detail():
    r = _client().get("/api/trace/52166-1781074860003-1415")
    body = r.json()
    assert len(body["data"]["events"]) >= 5


def test_plugin_list():
    r = _client().get("/api/plugin/list")
    body = r.json()
    assert body["error"] is None
    assert isinstance(body["data"], list)
    names = [p["name"] for p in body["data"]]
    assert "ftp" in names

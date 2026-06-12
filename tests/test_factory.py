"""Factory 模式分发：mock/real/auto."""
from app.clients.base import ApmClient
from app.clients.factory import get_apm_client, reset_client


def test_factory_mock_mode(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "mock")
    reset_client()
    c = get_apm_client()
    assert isinstance(c, ApmClient)
    assert c.mode == "mock"


def test_factory_real_mode(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "real")
    monkeypatch.setattr("app.config.settings.huawei_ak", "x")
    monkeypatch.setattr("app.config.settings.huawei_sk", "y")
    reset_client()
    c = get_apm_client()
    assert c.mode == "real"


def test_factory_auto_mode_falls_back_to_mock(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "auto")
    monkeypatch.setattr("app.config.settings.huawei_ak", "")
    monkeypatch.setattr("app.config.settings.huawei_sk", "")
    reset_client()
    c = get_apm_client()
    assert c.mode == "mock", "auto falls back to mock when no creds"

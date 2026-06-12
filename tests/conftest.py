"""共享 pytest fixtures."""
import pytest

from app import config as _config_module


@pytest.fixture(autouse=True)
def _reset_settings_cache():
    """清掉 settings 的 cached_property，使 monkeypatch 重新计算。

    cached_property 在 settings 实例上只算一次：先访问过 `apm_endpoint` 后，
    后续 monkeypatch.setattr("settings.apm_endpoint_override", ...) 不会
    影响缓存值，导致 RealClient 仍然发到旧的 apm.sn-region-1.myhuaweicloud.com。
    """
    yield
    # 还原：删除 cached_property 在实例 __dict__ 上注入的值
    for name in ("apm_endpoint", "plugin_list"):
        _config_module.settings.__dict__.pop(name, None)

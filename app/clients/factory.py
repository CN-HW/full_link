"""按 settings.apm_mode 选 RealClient / MockClient。"""
from app.clients.base import ApmClient
from app.config import settings

_singleton: ApmClient | None = None


def get_apm_client() -> ApmClient:
    global _singleton
    if _singleton is not None:
        return _singleton

    from app.clients.mock import MockClient
    from app.clients.real import RealClient

    mode = settings.apm_mode.lower()

    if mode == "mock":
        _singleton = MockClient()
    elif mode == "real":
        if not (settings.huawei_ak and settings.huawei_sk):
            raise RuntimeError("APM_MODE=real but HUAWEI_AK/SK not set")
        _singleton = RealClient()
    elif mode == "auto":
        _singleton = RealClient() if settings.huawei_ak and settings.huawei_sk else MockClient()
    else:
        raise ValueError(f"unknown APM_MODE: {settings.apm_mode}")

    return _singleton


def reset_client() -> None:
    """测试用。"""
    global _singleton
    _singleton = None

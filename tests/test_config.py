from app.config import Settings


def test_default_values(monkeypatch):
    for k in ("APM_MODE", "APM_REGION", "APM_BUSINESS_ID",
              "HUAWEI_AK", "HUAWEI_SK", "IAM_ENDPOINT"):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None)
    assert s.apm_mode == "auto"
    assert s.apm_region == "sn-region-1"
    assert s.apm_business_id == 18
    assert s.cache_ttl_default == 30
    assert s.cache_ttl_alarm == 5


def test_endpoint_builder():
    s = Settings(_env_file=None, apm_region="cn-north-4")
    assert s.apm_endpoint == "https://apm.cn-north-4.myhuaweicloud.com"


def test_endpoint_override():
    s = Settings(_env_file=None,
                 apm_endpoint_override="https://apm.private.local")
    assert s.apm_endpoint == "https://apm.private.local"

"""集中管理所有环境变量配置."""
from functools import cached_property

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 模式
    apm_mode: str = "auto"           # real | mock | auto
    apm_region: str = "sn-region-1"
    apm_business_id: int = 18

    # 凭据
    huawei_ak: str = ""
    huawei_sk: str = ""
    huawei_account: str = ""
    huawei_password: str = ""
    huawei_domain: str = ""

    # 端点
    iam_endpoint: str = "https://iam.myhuaweicloud.com"
    apm_endpoint_override: str = ""

    # 缓存
    cache_ttl_default: int = 30
    cache_ttl_alarm: int = 5
    cache_ttl_iam: int = 23 * 3600

    # 路径
    fixtures_dir: str = "./fixtures"
    frontend_dir: str = "./frontend"

    # 插件
    plugin_enabled: str = "ftp_probe,nacos_probe,ssl_probe"

    @cached_property
    def apm_endpoint(self) -> str:
        return self.apm_endpoint_override or f"https://apm.{self.apm_region}.myhuaweicloud.com"

    @cached_property
    def plugin_list(self) -> list[str]:
        return [p.strip() for p in self.plugin_enabled.split(",") if p.strip()]


settings = Settings()

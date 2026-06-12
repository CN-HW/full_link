"""ApmClient 抽象基类：所有 26 个 APM OpenAPI 端点的方法签名。

RealClient 用 httpx 实现，MockClient 用 fixtures 实现。
"""
from abc import ABC, abstractmethod
from typing import Any


class ApmClient(ABC):
    mode: str = "abstract"

    # ── CMDB 组（7 个） ─────────────────────────────────────────
    @abstractmethod
    async def get_business_list(self) -> dict[str, Any]: ...
    @abstractmethod
    async def get_business_detail(self, business_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_apps(self, business_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_app_envs(self, app_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_sub_business_detail(self, sub_business_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_topology_trees(self, business_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_env_tag_list(self) -> dict[str, Any]: ...

    # ── 拓扑组（2 个） ─────────────────────────────────────────
    @abstractmethod
    async def topology_business_search(self, business_id: int,
                                       start_time: int, end_time: int) -> dict[str, Any]: ...
    @abstractmethod
    async def topology_env_search(self, env_id: int,
                                  start_time: int, end_time: int) -> dict[str, Any]: ...

    # ── 调用链组（9 个） ───────────────────────────────────────
    @abstractmethod
    async def transaction_search(self, business_id: int, env_id: int | None,
                                 start_time: int, end_time: int,
                                 page: int = 1, page_size: int = 20,
                                 url: str | None = None) -> dict[str, Any]: ...
    @abstractmethod
    async def transaction_detail(self, business_id: int, trace_id: str) -> dict[str, Any]: ...
    @abstractmethod
    async def transaction_business_env(self, business_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def entry_call_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 10,
                                order_by: str = "") -> dict[str, Any]: ...
    @abstractmethod
    async def transaction_config_search(self, business_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def trace_get_events(self, trace_id: str) -> dict[str, Any]: ...
    @abstractmethod
    async def trace_get_event_detail(self, trace_id: str, event_id: str) -> dict[str, Any]: ...
    @abstractmethod
    async def trace_span_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 20) -> dict[str, Any]: ...
    @abstractmethod
    async def trace_topology(self, trace_id: str) -> dict[str, Any]: ...

    # ── 视图指标组（6 个） ─────────────────────────────────────
    @abstractmethod
    async def get_env_monitor_item_list(self, env_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_env_instance_list(self, env_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def get_monitor_item_view_config(self, env_id: int, collector_id: int) -> dict[str, Any]: ...
    @abstractmethod
    async def metric_raw_table(self, business_id: int, env_id: int | None,
                               instance_id: int | None, metric_set: str,
                               start_time: int, end_time: int,
                               page: int = 1, page_size: int = 50,
                               service_type: str = "APP") -> dict[str, Any]: ...
    @abstractmethod
    async def metric_clob_detail(self, business_id: int, env_id: int,
                                 metric_id: str) -> dict[str, Any]: ...
    @abstractmethod
    async def get_monitor_item_detail(self, collector_id: int) -> dict[str, Any]: ...

    # ── 告警组（2 个） ─────────────────────────────────────────
    @abstractmethod
    async def get_alarm_data_list(self, business_id: int,
                                  start_time: int, end_time: int,
                                  page: int = 1, page_size: int = 20) -> dict[str, Any]: ...
    @abstractmethod
    async def get_alarm_notify_list(self, business_id: int) -> dict[str, Any]: ...

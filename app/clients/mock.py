"""MockClient 占位：Task 12 完整实现。"""
from typing import Any

from app.clients.base import ApmClient


class MockClient(ApmClient):
    mode = "mock"

    async def get_business_list(self) -> dict[str, Any]:
        raise NotImplementedError

    async def get_business_detail(self, business_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_apps(self, business_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_app_envs(self, app_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_sub_business_detail(self, sub_business_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_topology_trees(self, business_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_env_tag_list(self) -> dict[str, Any]:
        raise NotImplementedError

    async def topology_business_search(
        self, business_id: int, start_time: int, end_time: int,
    ) -> dict[str, Any]:
        raise NotImplementedError

    async def topology_env_search(
        self, env_id: int, start_time: int, end_time: int,
    ) -> dict[str, Any]:
        raise NotImplementedError

    async def transaction_search(self, business_id: int, env_id: int | None,
                                 start_time: int, end_time: int,
                                 page: int = 1, page_size: int = 20,
                                 url: str | None = None) -> dict[str, Any]:
        raise NotImplementedError

    async def transaction_detail(self, business_id: int, trace_id: str) -> dict[str, Any]:
        raise NotImplementedError

    async def transaction_business_env(self, business_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def entry_call_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 10,
                                order_by: str = "") -> dict[str, Any]:
        raise NotImplementedError

    async def transaction_config_search(self, business_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def trace_get_events(self, trace_id: str) -> dict[str, Any]:
        raise NotImplementedError

    async def trace_get_event_detail(self, trace_id: str, event_id: str) -> dict[str, Any]:
        raise NotImplementedError

    async def trace_span_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 20) -> dict[str, Any]:
        raise NotImplementedError

    async def trace_topology(self, trace_id: str) -> dict[str, Any]:
        raise NotImplementedError

    async def get_env_monitor_item_list(self, env_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_env_instance_list(self, env_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_monitor_item_view_config(self, env_id: int, collector_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def metric_raw_table(self, business_id: int, env_id: int | None,
                               instance_id: int | None, metric_set: str,
                               start_time: int, end_time: int,
                               page: int = 1, page_size: int = 50,
                               service_type: str = "APP") -> dict[str, Any]:
        raise NotImplementedError

    async def metric_clob_detail(self, business_id: int, env_id: int, metric_id: str) -> dict[str, Any]:
        raise NotImplementedError

    async def get_monitor_item_detail(self, collector_id: int) -> dict[str, Any]:
        raise NotImplementedError

    async def get_alarm_data_list(self, business_id: int,
                                  start_time: int, end_time: int,
                                  page: int = 1, page_size: int = 20) -> dict[str, Any]:
        raise NotImplementedError

    async def get_alarm_notify_list(self, business_id: int) -> dict[str, Any]:
        raise NotImplementedError

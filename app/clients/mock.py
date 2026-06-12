"""MockClient：按方法名 → fixture 文件映射，读 JSON 返回。"""
import json
from pathlib import Path
from typing import Any

from app.clients.base import ApmClient
from app.config import settings


def _load(name: str, default: dict[str, Any] | None = None) -> dict[str, Any]:
    p = Path(settings.fixtures_dir) / f"{name}.json"
    if not p.exists():
        return default if default is not None else {}
    with p.open("r", encoding="utf-8") as f:
        result: dict[str, Any] = json.load(f)
        return result


class MockClient(ApmClient):
    mode = "mock"

    # ── CMDB 7 ────────────────────────────────────────
    async def get_business_list(self) -> dict[str, Any]:
        return _load("business-list")

    async def get_business_detail(self, business_id: int) -> dict[str, Any]:
        return _load(f"business-detail-{business_id}",
                     {"business_id": business_id, "business_name": "Domestic_IT_innovation"})

    async def get_apps(self, business_id: int) -> dict[str, Any]:
        return _load(f"apps-{business_id}")

    async def get_app_envs(self, app_id: int) -> dict[str, Any]:
        return _load(f"app-envs-{app_id}",
                     {"env_list": [{"env_id": 11, "env_name": "sn-dljyblue-innet"}]})

    async def get_sub_business_detail(self, sub_business_id: int) -> dict[str, Any]:
        return _load(f"sub-business-{sub_business_id}", {"sub_business_id": sub_business_id})

    async def get_topology_trees(self, business_id: int) -> dict[str, Any]:
        return _load(f"topology-trees-{business_id}", {"trees": []})

    async def get_env_tag_list(self) -> dict[str, Any]:
        return _load("env-tag-list", {"tag_list": ["prod", "dev"]})

    # ── 拓扑 2 ────────────────────────────────────────
    async def topology_business_search(
        self, business_id: int, start_time: int, end_time: int,
    ) -> dict[str, Any]:
        return _load(f"topology-{business_id}")

    async def topology_env_search(self, env_id: int, start_time: int, end_time: int) -> dict[str, Any]:
        return _load(f"topology-env-{env_id}", _load(f"topology-{settings.apm_business_id}"))

    # ── 调用链 9 ───────────────────────────────────────
    async def transaction_search(self, business_id: int, env_id: int | None,
                                 start_time: int, end_time: int,
                                 page: int = 1, page_size: int = 20,
                                 url: str | None = None) -> dict[str, Any]:
        return _load(f"trace-search-{env_id}", _load("trace-search-11"))

    async def transaction_detail(self, business_id: int, trace_id: str) -> dict[str, Any]:
        return _load(f"trace-detail-{trace_id}", _load("trace-events-default"))

    async def transaction_business_env(self, business_id: int) -> dict[str, Any]:
        return _load(f"business-env-{business_id}",
                     {"envs": [{"env_id": 11, "env_name": "sn-dljyblue-innet"}]})

    async def entry_call_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 10,
                                order_by: str = "") -> dict[str, Any]:
        return _load(f"entry-call-{env_id}", _load("entry-call-11"))

    async def transaction_config_search(self, business_id: int) -> dict[str, Any]:
        return _load("trace-config", {"trace_config": {}})

    async def trace_get_events(self, trace_id: str) -> dict[str, Any]:
        return _load(f"trace-events-{trace_id}", _load("trace-events-default"))

    async def trace_get_event_detail(self, trace_id: str, event_id: str) -> dict[str, Any]:
        return _load(f"trace-event-{event_id}", {"event_id": event_id, "detail": {}})

    async def trace_span_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 20) -> dict[str, Any]:
        return _load("span-search", {"spans": []})

    async def trace_topology(self, trace_id: str) -> dict[str, Any]:
        return _load(f"trace-topology-{trace_id}", {"nodes": [], "edges": []})

    # ── 视图指标 6 ─────────────────────────────────────
    async def get_env_monitor_item_list(self, env_id: int) -> dict[str, Any]:
        return _load(f"env-monitor-item-list-{env_id}")

    async def get_env_instance_list(self, env_id: int) -> dict[str, Any]:
        return _load(f"env-instance-list-{env_id}")

    async def get_monitor_item_view_config(self, env_id: int, collector_id: int) -> dict[str, Any]:
        return _load(f"view-config-{env_id}-{collector_id}", {"config": {}})

    async def metric_raw_table(self, business_id: int, env_id: int | None,
                               instance_id: int | None, metric_set: str,
                               start_time: int, end_time: int,
                               page: int = 1, page_size: int = 50,
                               service_type: str = "APP") -> dict[str, Any]:
        return _load(f"metric-raw-{metric_set}", _load("metric-raw-table"))

    async def metric_clob_detail(self, business_id: int, env_id: int,
                                 metric_id: str) -> dict[str, Any]:
        return _load(f"clob-{metric_id}", {"detail": ""})

    async def get_monitor_item_detail(self, collector_id: int) -> dict[str, Any]:
        return _load(f"monitor-item-{collector_id}", {"collector_id": collector_id})

    # ── 告警 2 ────────────────────────────────────────
    async def get_alarm_data_list(self, business_id: int, start_time: int, end_time: int,
                                  page: int = 1, page_size: int = 20) -> dict[str, Any]:
        return _load("alarm-list")

    async def get_alarm_notify_list(self, business_id: int) -> dict[str, Any]:
        return _load("alarm-notify", {"notify_list": []})

"""指标编排。"""
import time
from typing import Any

from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=30, namespace="metric")
async def get_app_metrics(business_id: int, env_id: int, metric_set: str = "url") -> dict[str, Any]:
    c = get_apm_client()
    now = int(time.time())
    return await c.metric_raw_table(business_id, env_id, None, metric_set, now - 1800, now)


@async_cached(ttl=60, namespace="metric")
async def get_monitor_items(env_id: int) -> list[dict[str, Any]]:
    c = get_apm_client()
    r = await c.get_env_monitor_item_list(env_id)
    return r.get("monitor_items", [])  # type: ignore[no-any-return]


@async_cached(ttl=30, namespace="metric")
async def get_instances(env_id: int) -> list[dict[str, Any]]:
    c = get_apm_client()
    r = await c.get_env_instance_list(env_id)
    return r.get("instances", [])  # type: ignore[no-any-return]

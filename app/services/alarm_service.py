"""告警编排。"""
import time
from typing import Any

from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=5, namespace="alarm")
async def list_active_alarms(business_id: int) -> list[dict[str, Any]]:
    c = get_apm_client()
    now = int(time.time())
    r = await c.get_alarm_data_list(business_id, now - 86400, now)
    alarms = r.get("alarm_list", [])
    return [a for a in alarms if a.get("status") == "firing"]


@async_cached(ttl=30, namespace="alarm")
async def list_all_alarms(business_id: int) -> list[dict[str, Any]]:
    c = get_apm_client()
    now = int(time.time())
    r = await c.get_alarm_data_list(business_id, now - 86400, now)
    return r.get("alarm_list", [])  # type: ignore[no-any-return]

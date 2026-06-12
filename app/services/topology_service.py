"""拓扑编排 + 全局总览（KPI + 拓扑 + 告警并发聚合）."""
import asyncio
import time
from typing import Any

from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=30, namespace="topology")
async def get_business_topology(business_id: int) -> dict[str, Any]:
    c = get_apm_client()
    now = int(time.time())
    return await c.topology_business_search(business_id, now - 1800, now)


@async_cached(ttl=30, namespace="topology")
async def get_global_overview(business_id: int) -> dict[str, Any]:
    """首页大屏：apps + topology + alarms 并发拉，聚合为 KPI 和数据块。"""
    from app.services.alarm_service import list_active_alarms
    from app.services.cmdb_service import list_apps

    c = get_apm_client()
    now = int(time.time())

    apps_task = list_apps(business_id)
    topo_task = c.topology_business_search(business_id, now - 1800, now)
    alarms_task = list_active_alarms(business_id)

    apps, topo, alarms = await asyncio.gather(
        apps_task, topo_task, alarms_task, return_exceptions=True
    )

    if isinstance(apps, BaseException):
        apps = []
    if isinstance(topo, BaseException):
        topo = {"nodes": [], "edges": []}
    if isinstance(alarms, BaseException):
        alarms = []

    total_instances = sum(a.get("instance_count", 0) for a in apps)
    healthy = sum(a.get("healthy", 0) for a in apps)

    return {
        "kpis": {
            "app_count": len(apps),
            "instance_count": total_instances,
            "agent_healthy": healthy,
            "agent_offline": total_instances - healthy,
            "alarm_count": len(alarms),
        },
        "topology": topo,
        "alarms": alarms,
    }

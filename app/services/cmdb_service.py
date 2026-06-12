"""CMDB 编排。"""
from typing import Any

from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=300, namespace="cmdb")
async def get_business_overview() -> list[dict[str, Any]]:
    c = get_apm_client()
    r = await c.get_business_list()
    return r.get("business_list", [])  # type: ignore[no-any-return]


@async_cached(ttl=60, namespace="cmdb")
async def list_apps(business_id: int) -> list[dict[str, Any]]:
    c = get_apm_client()
    r = await c.get_apps(business_id)
    return r.get("app_list", [])  # type: ignore[no-any-return]


@async_cached(ttl=60, namespace="cmdb")
async def list_envs(app_id: int) -> list[dict[str, Any]]:
    c = get_apm_client()
    r = await c.get_app_envs(app_id)
    return r.get("env_list", [])  # type: ignore[no-any-return]

"""Trace 编排。"""
import asyncio
import time
from typing import Any

from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=30, namespace="trace")
async def get_top_traces_for_replay(business_id: int, env_id: int, top_n: int = 3) -> list[dict[str, Any]]:
    """场景②大屏用：拉 top-N entry-calls，每个再拉一条 trace events 用于回放."""
    c = get_apm_client()
    now = int(time.time())

    calls = await c.entry_call_search(business_id, env_id, now - 60, now,
                                      page=1, page_size=top_n, order_by="call_count desc")
    entries = (calls.get("entry_calls") or [])[:top_n]
    if not entries:
        return []

    async def fetch_for(entry: dict[str, Any]) -> dict[str, Any]:
        traces = await c.transaction_search(business_id, env_id, now - 60, now,
                                            page=1, page_size=1, url=entry.get("url"))
        first = (traces.get("traces") or [{}])[0]
        events = await c.trace_get_events(first.get("trace_id", "default"))
        return {"entry": entry, "trace": first, "spans": events.get("events", [])}

    results = await asyncio.gather(*(fetch_for(e) for e in entries), return_exceptions=True)
    return [r for r in results if not isinstance(r, BaseException)]


@async_cached(ttl=10, namespace="trace")
async def search_traces(business_id: int, env_id: int, page: int = 1, page_size: int = 20,
                        url: str | None = None) -> dict[str, Any]:
    c = get_apm_client()
    now = int(time.time())
    return await c.transaction_search(business_id, env_id, now - 3600, now,
                                      page=page, page_size=page_size, url=url)


@async_cached(ttl=60, namespace="trace")
async def get_trace_detail(trace_id: str) -> dict[str, Any]:
    c = get_apm_client()
    return await c.trace_get_events(trace_id)

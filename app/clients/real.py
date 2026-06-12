"""RealClient：通过 httpx 调华为云 APM 2.0 OpenAPI。"""
import asyncio
from typing import Any

import httpx

from app.clients.base import ApmClient
from app.clients.iam import IamClient
from app.config import settings


class RealClient(ApmClient):
    mode = "real"

    def __init__(self, *, timeout: float = 5.0, max_retries: int = 2) -> None:
        self.endpoint = settings.apm_endpoint
        self.timeout = timeout
        self.max_retries = max_retries
        self.iam = IamClient(
            endpoint=settings.iam_endpoint,
            ak=settings.huawei_ak, sk=settings.huawei_sk,
            username=settings.huawei_account, password=settings.huawei_password,
            domain=settings.huawei_domain,
            project_name=settings.apm_region,
        )

    async def _request(self, method: str, path: str, *,
                       params: dict[str, Any] | None = None,
                       body: dict[str, Any] | None = None) -> dict[str, Any]:
        token = await self.iam.get_token()
        url = f"{self.endpoint}{path}"
        headers = {"X-Auth-Token": token, "Content-Type": "application/json"}

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as ac:
                    resp = await ac.request(method, url, params=params, json=body, headers=headers)
                    if resp.status_code in (401, 403):
                        token = await self.iam.get_token(force=True)
                        headers["X-Auth-Token"] = token
                        continue
                    resp.raise_for_status()
                    if resp.content:
                        result: dict[str, Any] = resp.json()
                        return result
                    return {}
            except (httpx.HTTPError, httpx.TimeoutException) as e:
                last_err = e
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (3 ** attempt))
                    continue
                raise
        if last_err:
            raise last_err
        return {}

    # ── CMDB 7 ───────────────────────────────────────────────
    async def get_business_list(self) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/business/get-business-list")

    async def get_business_detail(self, business_id: int) -> dict[str, Any]:
        return await self._request("GET", f"/v1/apm2/openapi/cmdb/business/get-business-detail/{business_id}")

    async def get_apps(self, business_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/apps/get-apps",
                                   params={"business_id": business_id})

    async def get_app_envs(self, app_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/envs/get-app-envs",
                                   params={"app_id": app_id})

    async def get_sub_business_detail(self, sub_business_id: int) -> dict[str, Any]:
        return await self._request(
            "GET",
            f"/v1/apm2/openapi/cmdb/sub-business/get-sub-business-detail/{sub_business_id}",
        )

    async def get_topology_trees(self, business_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/topology-trees/get-topology-trees",
                                   params={"business_id": business_id})

    async def get_env_tag_list(self) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/tag/get-env-tag-list")

    # ── 拓扑 2 ───────────────────────────────────────────────
    async def topology_business_search(self, business_id: int,
                                       start_time: int, end_time: int) -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/topology/business-search",
            body={"business_id": business_id, "start_time": start_time, "end_time": end_time})

    async def topology_env_search(self, env_id: int,
                                  start_time: int, end_time: int) -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/topology/env-search",
            body={"env_id": env_id, "start_time": start_time, "end_time": end_time})

    # ── 调用链 9 ─────────────────────────────────────────────
    async def transaction_search(self, business_id: int, env_id: int | None,
                                 start_time: int, end_time: int,
                                 page: int = 1, page_size: int = 20,
                                 url: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "region": "",
            "business_id": int(business_id),
            "env_id": int(env_id) if env_id else None,
            "start_time": int(start_time), "end_time": int(end_time),
            "page": int(page), "page_size": int(page_size),
            "trace_state": "ALL",
        }
        if url:
            body["url"] = url
        return await self._request("POST", "/v1/apm2/openapi/transaction/search", body=body)

    async def transaction_detail(self, business_id: int, trace_id: str) -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/transaction/detail",
            body={"business_id": int(business_id), "trace_id": trace_id})

    async def transaction_business_env(self, business_id: int) -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/transaction/business-env",
            body={"business_id": int(business_id)})

    async def entry_call_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 10,
                                order_by: str = "") -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/entry-call/search",
            body={"region": "",
                  "business_id": int(business_id),
                  "env_id": int(env_id) if env_id else None,
                  "start_time": str(int(start_time) * 1000),
                  "end_time": str(int(end_time) * 1000),
                  "page": int(page), "page_size": int(page_size),
                  "order_by": order_by, "request_id": ""})

    async def transaction_config_search(self, business_id: int) -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/transaction/transaction-config-search",
            body={"business_id": int(business_id)})

    async def trace_get_events(self, trace_id: str) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/trace/get-trace-events",
            params={"trace_id": trace_id})

    async def trace_get_event_detail(self, trace_id: str, event_id: str) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/trace/get-event-detail",
            params={"trace_id": trace_id, "event_id": event_id})

    async def trace_span_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 20) -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/view/trace/span-search",
            body={"business_id": int(business_id),
                  "env_id": int(env_id) if env_id else None,
                  "start_time": int(start_time), "end_time": int(end_time),
                  "page": int(page), "page_size": int(page_size)})

    async def trace_topology(self, trace_id: str) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/trace/topology",
            params={"trace_id": trace_id})

    # ── 视图指标 6 ───────────────────────────────────────────
    async def get_env_monitor_item_list(self, env_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/mainview/get-env-monitor-item-list",
            params={"env_id": env_id})

    async def get_env_instance_list(self, env_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/mainview/get-env-instance-list",
            params={"env_id": env_id})

    async def get_monitor_item_view_config(self, env_id: int, collector_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/config/get-monitor-item-view-config",
            params={"env_id": env_id, "collector_id": collector_id})

    async def metric_raw_table(self, business_id: int, env_id: int | None,
                               instance_id: int | None, metric_set: str,
                               start_time: int, end_time: int,
                               page: int = 1, page_size: int = 50,
                               service_type: str = "APP") -> dict[str, Any]:
        return await self._request("POST", "/v1/apm2/openapi/view/metric/raw-table",
            body={"region": "",
                  "business_id": int(business_id),
                  "env_id": int(env_id) if env_id else None,
                  "instance_id": int(instance_id) if instance_id else None,
                  "metric_set": metric_set,
                  "start_time": int(start_time), "end_time": int(end_time),
                  "page": int(page), "page_size": int(page_size),
                  "service_type": service_type})

    async def metric_clob_detail(self, business_id: int, env_id: int,
                                 metric_id: str) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/view/metric/get-clob-detail",
            params={"business_id": business_id, "env_id": env_id, "metric_id": metric_id})

    async def get_monitor_item_detail(self, collector_id: int) -> dict[str, Any]:
        return await self._request(
            "GET",
            "/v1/apm2/openapi/apm-service/monitor-item-mgr/get-monitor-item-detail",
            params={"collector_id": collector_id},
        )

    # ── 告警 2 ────────────────────────────────────────────────
    async def get_alarm_data_list(self, business_id: int,
                                  start_time: int, end_time: int,
                                  page: int = 1, page_size: int = 20) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/alarm/data/get-alarm-data-list",
            params={"business_id": business_id, "start_time": start_time, "end_time": end_time,
                    "page": page, "page_size": page_size})

    async def get_alarm_notify_list(self, business_id: int) -> dict[str, Any]:
        return await self._request("GET", "/v1/apm2/openapi/alarm/data/get-alarm-notify-list",
            params={"business_id": business_id})

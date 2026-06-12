from typing import Any

from fastapi import APIRouter

from app.envelope import ApiEnvelope, ok
from app.services import metric_service

router = APIRouter(prefix="/api/metric", tags=["metric"])


@router.get("/app")
async def app_metrics(business_id: int, env_id: int, metric_set: str = "url") -> ApiEnvelope[Any]:
    return ok(await metric_service.get_app_metrics(business_id, env_id, metric_set))


@router.get("/monitor-items")
async def monitor_items(env_id: int) -> ApiEnvelope[Any]:
    return ok(await metric_service.get_monitor_items(env_id))


@router.get("/instances")
async def instances(env_id: int) -> ApiEnvelope[Any]:
    return ok(await metric_service.get_instances(env_id))

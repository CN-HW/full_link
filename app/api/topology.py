from typing import Any

from fastapi import APIRouter, Query

from app.config import settings
from app.envelope import ApiEnvelope, degraded, ok
from app.services import topology_service

router = APIRouter(prefix="/api/topology", tags=["topology"])


@router.get("/global")
async def global_overview(business_id: int | None = Query(default=None)) -> ApiEnvelope[Any]:
    bid = business_id or settings.apm_business_id
    try:
        return ok(await topology_service.get_global_overview(bid))
    except Exception as e:
        return degraded({"kpis": {}, "topology": {"nodes": [], "edges": []}, "alarms": []}, str(e))


@router.get("/business")
async def business_topology(business_id: int | None = Query(default=None)) -> ApiEnvelope[Any]:
    bid = business_id or settings.apm_business_id
    return ok(await topology_service.get_business_topology(bid))

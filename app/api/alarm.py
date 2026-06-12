from typing import Any

from fastapi import APIRouter, Query

from app.envelope import ApiEnvelope, ok
from app.services import alarm_service

router = APIRouter(prefix="/api/alarm", tags=["alarm"])


@router.get("/list")
async def list_alarms(business_id: int = Query(...)) -> ApiEnvelope[Any]:
    return ok(await alarm_service.list_active_alarms(business_id))


@router.get("/all")
async def all_alarms(business_id: int = Query(...)) -> ApiEnvelope[Any]:
    return ok(await alarm_service.list_all_alarms(business_id))

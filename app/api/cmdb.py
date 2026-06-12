from typing import Any

from fastapi import APIRouter, Query

from app.envelope import ApiEnvelope, ok
from app.services import cmdb_service

router = APIRouter(prefix="/api/cmdb", tags=["cmdb"])


@router.get("/business")
async def business_list() -> ApiEnvelope[Any]:
    return ok(await cmdb_service.get_business_overview())


@router.get("/apps")
async def apps(business_id: int = Query(...)) -> ApiEnvelope[Any]:
    return ok(await cmdb_service.list_apps(business_id))


@router.get("/envs")
async def envs(app_id: int = Query(...)) -> ApiEnvelope[Any]:
    return ok(await cmdb_service.list_envs(app_id))

from typing import Any

from fastapi import APIRouter

from app.envelope import ApiEnvelope, ok
from app.plugins.base import PluginManager

router = APIRouter(prefix="/api/plugin", tags=["plugin"])
_mgr = PluginManager.discover()


@router.get("/list")
async def list_plugins() -> ApiEnvelope[Any]:
    results = await _mgr.collect_all()
    return ok(results)


@router.get("/registry")
async def registry() -> ApiEnvelope[Any]:
    return ok([p.describe() for p in _mgr.probes])

from typing import Any

from fastapi import APIRouter

from app.envelope import ApiEnvelope, ok

router = APIRouter(prefix="/api/plugin", tags=["plugin"])


@router.get("/list")
async def list_plugins() -> ApiEnvelope[Any]:
    return ok([])

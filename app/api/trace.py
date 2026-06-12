from typing import Any

from fastapi import APIRouter

from app.envelope import ApiEnvelope, ok
from app.services import trace_service

router = APIRouter(prefix="/api/trace", tags=["trace"])


@router.get("/top-replay")
async def top_replay(business_id: int, env_id: int, top_n: int = 3) -> ApiEnvelope[Any]:
    return ok(await trace_service.get_top_traces_for_replay(business_id, env_id, top_n))


@router.get("/search")
async def search(business_id: int, env_id: int, page: int = 1,
                 page_size: int = 20, url: str | None = None) -> ApiEnvelope[Any]:
    return ok(await trace_service.search_traces(business_id, env_id, page, page_size, url))


@router.get("/{trace_id}")
async def detail(trace_id: str) -> ApiEnvelope[Any]:
    return ok(await trace_service.get_trace_detail(trace_id))

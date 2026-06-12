"""FastAPI app 入口。"""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api import alarm, cmdb, metric, plugin, topology, trace
from app.clients.factory import get_apm_client
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    c = get_apm_client()
    print(f"[startup] APM client mode = {c.mode}")
    yield


app = FastAPI(
    title="国家电网陕西电力 · 全链路监控 Dashboard",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(cmdb.router)
app.include_router(topology.router)
app.include_router(trace.router)
app.include_router(metric.router)
app.include_router(alarm.router)
app.include_router(plugin.router)


@app.get("/healthz")
async def healthz() -> JSONResponse:
    return JSONResponse({"status": "ok", "mode": get_apm_client().mode})


@app.get("/")
async def index() -> RedirectResponse:
    return RedirectResponse("/overview.html")


frontend = Path(settings.frontend_dir)
if frontend.exists():
    app.mount("/", StaticFiles(directory=str(frontend), html=True), name="frontend")

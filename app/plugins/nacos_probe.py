"""Nacos 配置中心探针."""
import os
from typing import Any

import httpx

from app.plugins.base import Probe


class NacosProbe(Probe):
    name = "nacos"
    display_name = "Nacos 配置中心"
    collect_interval_seconds = 60

    def __init__(self, base_url: str = ""):
        self.base_url = base_url or os.getenv("NACOS_PROBE_URL", "")

    async def collect(self) -> dict[str, Any]:
        if not self.base_url:
            return {"status": "disabled", "reason": "NACOS_PROBE_URL not set"}
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{self.base_url.rstrip('/')}/nacos/v1/console/health/liveness")
            return {"status": "online" if r.status_code == 200 else "down",
                    "code": r.status_code, "url": self.base_url}


PROBE = NacosProbe()

"""SSL 证书到期探针。"""
import asyncio
import os
import socket
import ssl
from datetime import datetime, timezone
from typing import Any

from app.plugins.base import Probe


class SslProbe(Probe):
    name = "ssl"
    display_name = "SSL 证书巡检"
    collect_interval_seconds = 21600

    def __init__(self, hosts: list[str] | None = None):
        env = os.getenv("SSL_PROBE_HOSTS", "")
        self.hosts = hosts or [h.strip() for h in env.split(",") if h.strip()]

    def _days_left(self, host: str, port: int = 443) -> int:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=5) as sock, \
             ctx.wrap_socket(sock, server_hostname=host) as ssock:
            cert = ssock.getpeercert()
        if cert is None:
            return -1
        not_after_raw = cert.get("notAfter")
        if not_after_raw:
            expire = datetime.strptime(str(not_after_raw), "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        else:
            return -1
        return (expire - datetime.now(timezone.utc)).days

    async def collect(self) -> dict[str, Any]:
        if not self.hosts:
            return {"status": "disabled", "reason": "SSL_PROBE_HOSTS not set"}
        loop = asyncio.get_event_loop()

        async def one(h: str) -> dict[str, Any]:
            try:
                d = await loop.run_in_executor(None, self._days_left, h)
                return {"host": h, "days_left": d, "warn": d < 60}
            except Exception as e:
                return {"host": h, "days_left": -1, "error": str(e)}

        results = await asyncio.gather(*(one(h) for h in self.hosts))
        return {"status": "online", "certs": results}


PROBE = SslProbe()

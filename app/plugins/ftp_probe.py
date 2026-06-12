"""FTP 主站探针：连通性 + 登录耗时 + 上传/下载 1KB 探测.

通过环境变量配置:
- FTP_PROBE_HOST, FTP_PROBE_PORT, FTP_PROBE_USER, FTP_PROBE_PASS
"""
import asyncio
import io
import os
import time
from ftplib import FTP, error_perm
from typing import Any

from app.plugins.base import Probe


class FtpProbe(Probe):
    name = "ftp"
    display_name = "FTP 主站"
    collect_interval_seconds = 30

    def __init__(self,
                 host: str = "",
                 port: int = 21,
                 username: str = "",
                 password: str = "",
                 timeout: float = 5.0):
        self.host = host or os.getenv("FTP_PROBE_HOST", "")
        self.port = port or int(os.getenv("FTP_PROBE_PORT", "21"))
        self.username = username or os.getenv("FTP_PROBE_USER", "")
        self.password = password or os.getenv("FTP_PROBE_PASS", "")
        self.timeout = timeout

    async def collect(self) -> dict[str, Any]:
        if not self.host:
            return {"status": "disabled", "reason": "FTP_PROBE_HOST not set"}
        return await asyncio.get_event_loop().run_in_executor(None, self._collect_sync)

    def _collect_sync(self) -> dict[str, Any]:
        ftp = FTP()
        ftp.connect(self.host, self.port, timeout=self.timeout)
        t0 = time.time()
        ftp.login(self.username, self.password)
        login_ms = int((time.time() - t0) * 1000)

        payload = io.BytesIO(b"x" * 1024)
        t1 = time.time()
        try:
            ftp.storbinary("STOR _probe_ping.bin", payload)
            upload_ms = int((time.time() - t1) * 1000)
        except error_perm:
            upload_ms = -1

        sink = io.BytesIO()
        t2 = time.time()
        try:
            ftp.retrbinary("RETR _probe_ping.bin", sink.write)
            download_ms = int((time.time() - t2) * 1000)
            ftp.delete("_probe_ping.bin")
        except error_perm:
            download_ms = -1

        ftp.quit()

        return {
            "status": "online",
            "host": f"{self.host}:{self.port}",
            "login_ms": login_ms,
            "upload_ms": upload_ms,
            "download_ms": download_ms,
        }


PROBE = FtpProbe()

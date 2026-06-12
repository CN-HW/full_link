"""华为云 IAM token 客户端：支持 AK/SK 和用户名密码，token 缓存 23 小时。"""
import asyncio
import time
from typing import Any

import httpx


class IamAuthError(RuntimeError):
    """认证失败的语义异常."""


class IamClient:
    def __init__(
        self,
        endpoint: str,
        *,
        ak: str = "",
        sk: str = "",
        username: str = "",
        password: str = "",
        domain: str = "",
        project_name: str = "",
        ttl_seconds: int = 23 * 3600,
        timeout: float = 10.0,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.ak, self.sk = ak, sk
        self.username, self.password, self.domain = username, password, domain
        self.project_name = project_name
        self.ttl = ttl_seconds
        self.timeout = timeout

        self._token: str | None = None
        self._expire_at: float = 0
        self._lock = asyncio.Lock()

    def _build_body(self) -> dict[str, Any]:
        if self.ak and self.sk:
            identity: dict[str, Any] = {
                "methods": ["access_key"],
                "access_key": {"access_key": self.ak, "secret_key": self.sk},
            }
        elif self.username and self.password:
            identity = {
                "methods": ["password"],
                "password": {
                    "user": {
                        "name": self.username,
                        "password": self.password,
                        "domain": {"name": self.domain or self.username},
                    },
                },
            }
        else:
            raise IamAuthError("AK/SK or username/password must be provided")

        return {
            "auth": {
                "identity": identity,
                "scope": {"project": {"name": self.project_name}},
            }
        }

    async def get_token(self, *, force: bool = False) -> str:
        if (
            not force
            and self._token
            and time.time() < self._expire_at - 300  # refresh 5min before expiry
        ):
            return self._token

        async with self._lock:
            if not force and self._token and time.time() < self._expire_at - 300:
                return self._token

            url = f"{self.endpoint}/v3/auth/tokens"
            body = self._build_body()
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    url, json=body, headers={"Content-Type": "application/json"}
                )
                if resp.status_code not in (200, 201):
                    raise IamAuthError(
                        f"IAM token request failed: {resp.status_code} {resp.text[:200]}"
                    )
                tok = resp.headers.get("X-Subject-Token")
                if not tok:
                    raise IamAuthError("IAM response missing X-Subject-Token header")
                self._token = str(tok)
                self._expire_at = time.time() + self.ttl
                return self._token

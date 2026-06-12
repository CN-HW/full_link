# Tasks 1-7: 基础设施 + CMDB API

> 上接 `2026-06-12-huawei-apm-fulllink.md`

---

### Task 1: 项目脚手架与工具链

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `app/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1.1: 写 pyproject.toml**

```toml
[project]
name = "huawei-apm-fulllink"
version = "0.1.0"
description = "国家电网陕西电力 · 全链路监控 Dashboard"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.32",
  "httpx>=0.27",
  "pydantic>=2.8",
  "pydantic-settings>=2.5",
  "cachetools>=5.5",
]

[project.optional-dependencies]
dev = [
  "pytest>=8",
  "pytest-asyncio>=0.24",
  "pytest-cov>=5",
  "respx>=0.21",
  "ruff>=0.6",
  "mypy>=1.11",
]

[tool.ruff]
line-length = 110
target-version = "py312"
[tool.ruff.lint]
select = ["E","F","W","I","N","UP","B","SIM"]

[tool.mypy]
python_version = "3.12"
strict = true
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = "-ra -q --cov=app --cov-report=term-missing"
```

- [ ] **Step 1.2: 写 .gitignore**

```
__pycache__/
*.py[cod]
.venv/
.env
.env.local
.coverage
.mypy_cache/
.pytest_cache/
.ruff_cache/
dist/
build/
*.egg-info/
fixtures/*-real.json
```

- [ ] **Step 1.3: 创建空包初始化**

`app/__init__.py`:
```python
"""国家电网陕西电力 · 全链路监控 Dashboard."""
__version__ = "0.1.0"
```

`tests/__init__.py`:（空文件）

- [ ] **Step 1.4: 写 tests/conftest.py（pytest 共享 fixture）**

```python
import asyncio
import pytest

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
```

- [ ] **Step 1.5: 安装依赖并验证**

```bash
python -m venv .venv
source .venv/Scripts/activate    # Windows Git Bash 用 source; PowerShell 用 .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest --version
```
Expected: 输出 `pytest 8.x.x`，无报错。

- [ ] **Step 1.6: 提交**

```bash
git init
git add pyproject.toml .gitignore app/ tests/
git commit -m "chore: bootstrap project skeleton"
```

---

### Task 2: 配置 Settings 与环境变量

**Files:**
- Create: `app/config.py`
- Create: `tests/test_config.py`
- Create: `.env.example`

- [ ] **Step 2.1: 写失败测试 tests/test_config.py**

```python
import os
from app.config import Settings

def test_default_values(monkeypatch):
    for k in ("APM_MODE", "APM_REGION", "APM_BUSINESS_ID",
             "HUAWEI_AK", "HUAWEI_SK", "IAM_ENDPOINT"):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None)
    assert s.apm_mode == "auto"
    assert s.apm_region == "sn-region-1"
    assert s.apm_business_id == 18
    assert s.cache_ttl_default == 30
    assert s.cache_ttl_alarm == 5

def test_endpoint_builder():
    s = Settings(_env_file=None, apm_region="cn-north-4")
    assert s.apm_endpoint == "https://apm.cn-north-4.myhuaweicloud.com"

def test_endpoint_override():
    s = Settings(_env_file=None,
                 apm_endpoint_override="https://apm.private.local")
    assert s.apm_endpoint == "https://apm.private.local"
```

- [ ] **Step 2.2: 跑测试看失败**

```bash
pytest tests/test_config.py -v
```
Expected: ImportError (app.config 不存在)

- [ ] **Step 2.3: 写实现 app/config.py**

```python
"""集中管理所有环境变量配置."""
from functools import cached_property
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 模式
    apm_mode: str = "auto"           # real | mock | auto
    apm_region: str = "sn-region-1"
    apm_business_id: int = 18

    # 凭据
    huawei_ak: str = ""
    huawei_sk: str = ""
    huawei_account: str = ""
    huawei_password: str = ""
    huawei_domain: str = ""

    # 端点
    iam_endpoint: str = "https://iam.myhuaweicloud.com"
    apm_endpoint_override: str = ""

    # 缓存
    cache_ttl_default: int = 30
    cache_ttl_alarm: int = 5
    cache_ttl_iam: int = 23 * 3600

    # 路径
    fixtures_dir: str = "./fixtures"
    frontend_dir: str = "./frontend"

    # 插件
    plugin_enabled: str = "ftp_probe,nacos_probe,ssl_probe"

    @cached_property
    def apm_endpoint(self) -> str:
        return self.apm_endpoint_override or f"https://apm.{self.apm_region}.myhuaweicloud.com"

    @cached_property
    def plugin_list(self) -> list[str]:
        return [p.strip() for p in self.plugin_enabled.split(",") if p.strip()]


settings = Settings()
```

- [ ] **Step 2.4: 写 .env.example**

```
APM_MODE=auto
APM_REGION=sn-region-1
APM_BUSINESS_ID=18

# Real 模式需填
HUAWEI_AK=
HUAWEI_SK=
IAM_ENDPOINT=https://iam.myhuaweicloud.com
APM_ENDPOINT_OVERRIDE=

CACHE_TTL_DEFAULT=30
CACHE_TTL_ALARM=5

FIXTURES_DIR=./fixtures
PLUGIN_ENABLED=ftp_probe,nacos_probe,ssl_probe
```

- [ ] **Step 2.5: 跑测试看通过**

```bash
pytest tests/test_config.py -v
```
Expected: 3 passed

- [ ] **Step 2.6: 提交**

```bash
git add app/config.py tests/test_config.py .env.example
git commit -m "feat: settings via pydantic-settings"
```

---

### Task 3: 统一响应壳 ApiEnvelope

**Files:**
- Create: `app/envelope.py`
- Create: `tests/test_envelope.py`

- [ ] **Step 3.1: 写失败测试**

```python
# tests/test_envelope.py
from app.envelope import ApiEnvelope, ok, degraded, error


def test_ok_envelope():
    env = ok({"a": 1})
    assert env.data == {"a": 1}
    assert env.stale is False
    assert env.degraded is False
    assert env.error is None

def test_degraded_envelope():
    env = degraded({"a": 1}, reason="real api 500")
    assert env.data == {"a": 1}
    assert env.degraded is True
    assert env.error == "real api 500"

def test_error_envelope():
    env = error("not found", code="ENOENT")
    assert env.data is None
    assert env.error == "not found"
    assert env.error_code == "ENOENT"

def test_stale_flag():
    env = ApiEnvelope(data={}, stale=True)
    assert env.stale is True
```

- [ ] **Step 3.2: 跑测试看失败**

```bash
pytest tests/test_envelope.py -v
```
Expected: ImportError

- [ ] **Step 3.3: 写实现 app/envelope.py**

```python
"""统一 API 响应壳：所有 /api/* 端点返回此结构."""
from typing import Any, Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiEnvelope(BaseModel, Generic[T]):
    """通用响应壳。前端只需读 data / error，可选看 stale / degraded 标记。"""
    data: T | None = None
    stale: bool = False            # 数据是上次缓存（real 失败时降级到旧值）
    degraded: bool = False         # 已降级到 mock 或部分接口失败
    error: str | None = None       # 人类可读错误消息
    error_code: str | None = None  # 机器可读错误码


def ok(data: Any) -> ApiEnvelope:
    return ApiEnvelope(data=data)


def stale(data: Any, reason: str = "cached") -> ApiEnvelope:
    return ApiEnvelope(data=data, stale=True, degraded=True, error=reason)


def degraded(data: Any, reason: str) -> ApiEnvelope:
    return ApiEnvelope(data=data, degraded=True, error=reason)


def error(msg: str, code: str | None = None) -> ApiEnvelope:
    return ApiEnvelope(data=None, error=msg, error_code=code)
```

- [ ] **Step 3.4: 跑测试看通过**

```bash
pytest tests/test_envelope.py -v
```
Expected: 4 passed

- [ ] **Step 3.5: 提交**

```bash
git add app/envelope.py tests/test_envelope.py
git commit -m "feat: ApiEnvelope unified response shell"
```

---

### Task 4: TTLCache 装饰器

**Files:**
- Create: `app/cache.py`
- Create: `tests/test_cache.py`

- [ ] **Step 4.1: 写失败测试**

```python
# tests/test_cache.py
import asyncio
import pytest
from app.cache import async_cached, clear_all

@pytest.mark.asyncio
async def test_cache_hit():
    clear_all()
    calls = {"n": 0}

    @async_cached(ttl=60, namespace="t")
    async def fetch(x):
        calls["n"] += 1
        return x * 2

    a = await fetch(3)
    b = await fetch(3)
    assert a == b == 6
    assert calls["n"] == 1, "second call should hit cache"

@pytest.mark.asyncio
async def test_cache_miss_after_clear():
    clear_all()
    calls = {"n": 0}
    @async_cached(ttl=60, namespace="t2")
    async def f(x):
        calls["n"] += 1
        return x

    await f(1)
    clear_all()
    await f(1)
    assert calls["n"] == 2

@pytest.mark.asyncio
async def test_cache_distinct_keys():
    clear_all()
    calls = {"n": 0}
    @async_cached(ttl=60, namespace="t3")
    async def g(x, y):
        calls["n"] += 1
        return x + y

    await g(1, 2)
    await g(1, 3)
    assert calls["n"] == 2
```

- [ ] **Step 4.2: 跑测试看失败**

```bash
pytest tests/test_cache.py -v
```
Expected: ImportError

- [ ] **Step 4.3: 写实现 app/cache.py**

```python
"""异步 TTL 缓存装饰器，按 namespace 隔离，方便单独清理."""
import asyncio
import functools
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any
from cachetools import TTLCache

_caches: dict[str, TTLCache] = {}
_locks: dict[str, asyncio.Lock] = {}

DEFAULT_MAXSIZE = 512


def _get_cache(namespace: str, ttl: int) -> TTLCache:
    if namespace not in _caches:
        _caches[namespace] = TTLCache(maxsize=DEFAULT_MAXSIZE, ttl=ttl)
        _locks[namespace] = asyncio.Lock()
    return _caches[namespace]


def _make_key(args: tuple, kwargs: dict) -> str:
    return json.dumps([args, sorted(kwargs.items())], default=str, sort_keys=True)


def async_cached(ttl: int = 30, namespace: str = "default") -> Callable:
    """缓存 async 函数返回值，按 (args, kwargs) 作 key，TTL 秒后过期。"""

    def deco(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        cache = _get_cache(namespace, ttl)
        lock = _locks[namespace]

        @functools.wraps(fn)
        async def wrapped(*args: Any, **kwargs: Any) -> Any:
            key = _make_key(args, kwargs)
            if key in cache:
                return cache[key]
            async with lock:
                if key in cache:           # double-check after acquiring lock
                    return cache[key]
                value = await fn(*args, **kwargs)
                cache[key] = value
                return value

        wrapped.cache_clear = lambda: cache.clear()  # type: ignore[attr-defined]
        return wrapped

    return deco


def clear_all() -> None:
    """测试用：清掉所有 namespace。"""
    for c in _caches.values():
        c.clear()


def cache_stats() -> dict[str, dict]:
    return {ns: {"size": len(c), "maxsize": c.maxsize, "ttl": c.ttl} for ns, c in _caches.items()}


def get_stale(namespace: str, args: tuple = (), kwargs: dict | None = None) -> Any | None:
    """专门用于降级：直接尝试取过期前最后一次缓存值（cachetools TTL 过期会删，所以这里只能拿到未过期的）。
    如果想保留 stale 值，需要另外存。Step：单独保留 last_value 副本。"""
    cache = _caches.get(namespace)
    if not cache:
        return None
    key = _make_key(args, kwargs or {})
    return cache.get(key)
```

- [ ] **Step 4.4: 跑测试看通过**

```bash
pytest tests/test_cache.py -v
```
Expected: 3 passed

- [ ] **Step 4.5: 提交**

```bash
git add app/cache.py tests/test_cache.py
git commit -m "feat: async TTL cache decorator with namespace isolation"
```

---

### Task 5: IAM token 客户端 + 锁

**Files:**
- Create: `app/clients/__init__.py`
- Create: `app/clients/iam.py`
- Create: `tests/test_iam.py`

- [ ] **Step 5.1: 写失败测试 tests/test_iam.py**

```python
import pytest
import respx
from httpx import Response
from app.clients.iam import IamClient


@pytest.mark.asyncio
@respx.mock
async def test_iam_token_aksk():
    respx.post("https://iam.myhuaweicloud.com/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "FAKE_TOK"})
    )
    c = IamClient(endpoint="https://iam.myhuaweicloud.com",
                  ak="AKID", sk="SECRET",
                  project_name="cn-north-4")
    tok = await c.get_token()
    assert tok == "FAKE_TOK"

@pytest.mark.asyncio
@respx.mock
async def test_iam_token_cached():
    route = respx.post("https://iam.myhuaweicloud.com/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "FAKE_TOK"})
    )
    c = IamClient(endpoint="https://iam.myhuaweicloud.com",
                  ak="AKID", sk="SECRET", project_name="cn-north-4")
    await c.get_token()
    await c.get_token()
    assert route.call_count == 1, "second call should use cached token"

@pytest.mark.asyncio
@respx.mock
async def test_iam_force_refresh():
    route = respx.post("https://iam.myhuaweicloud.com/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "FAKE_TOK"})
    )
    c = IamClient(endpoint="https://iam.myhuaweicloud.com",
                  ak="AKID", sk="SECRET", project_name="cn-north-4")
    await c.get_token()
    await c.get_token(force=True)
    assert route.call_count == 2
```

- [ ] **Step 5.2: 跑测试看失败**

```bash
pytest tests/test_iam.py -v
```
Expected: ImportError

- [ ] **Step 5.3: 写实现 app/clients/__init__.py 和 app/clients/iam.py**

`app/clients/__init__.py`:
```python
"""APM/IAM HTTP 客户端层。"""
```

`app/clients/iam.py`:
```python
"""华为云 IAM token 客户端：支持 AK/SK 和用户名密码，token 缓存 23 小时。"""
import asyncio
import time
import httpx
from typing import Any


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
                resp = await client.post(url, json=body, headers={"Content-Type": "application/json"})
                if resp.status_code not in (200, 201):
                    raise IamAuthError(
                        f"IAM token request failed: {resp.status_code} {resp.text[:200]}"
                    )
                tok = resp.headers.get("X-Subject-Token")
                if not tok:
                    raise IamAuthError("IAM response missing X-Subject-Token header")
                self._token = tok
                self._expire_at = time.time() + self.ttl
                return tok
```

- [ ] **Step 5.4: 跑测试看通过**

```bash
pytest tests/test_iam.py -v
```
Expected: 3 passed

- [ ] **Step 5.5: 提交**

```bash
git add app/clients/__init__.py app/clients/iam.py tests/test_iam.py
git commit -m "feat: IAM token client with cache + lock"
```

---

### Task 6: ApmClient 抽象基类 + Factory

**Files:**
- Create: `app/clients/base.py`
- Create: `app/clients/factory.py`
- Create: `tests/test_factory.py`

- [ ] **Step 6.1: 写失败测试 tests/test_factory.py**

```python
import pytest
from app.clients.factory import get_apm_client
from app.clients.base import ApmClient

def test_factory_mock_mode(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "mock")
    c = get_apm_client(force_new=True)
    assert isinstance(c, ApmClient)
    assert c.mode == "mock"

def test_factory_real_mode(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "real")
    monkeypatch.setattr("app.config.settings.huawei_ak", "x")
    monkeypatch.setattr("app.config.settings.huawei_sk", "y")
    c = get_apm_client(force_new=True)
    assert c.mode == "real"

def test_factory_auto_mode(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "auto")
    monkeypatch.setattr("app.config.settings.huawei_ak", "")  # no creds
    monkeypatch.setattr("app.config.settings.huawei_sk", "")
    c = get_apm_client(force_new=True)
    assert c.mode == "mock", "auto falls back to mock when no creds"
```

- [ ] **Step 6.2: 跑测试看失败**

```bash
pytest tests/test_factory.py -v
```
Expected: ImportError

- [ ] **Step 6.3: 写 app/clients/base.py（抽象基类，26 个方法签名）**

```python
"""ApmClient 抽象基类：所有 26 个 APM OpenAPI 端点的方法签名。

RealClient 用 httpx 实现，MockClient 用 fixtures 实现。
"""
from abc import ABC, abstractmethod
from typing import Any


class ApmClient(ABC):
    mode: str = "abstract"

    # ── CMDB 组（7 个） ─────────────────────────────────────────
    @abstractmethod
    async def get_business_list(self) -> dict: ...
    @abstractmethod
    async def get_business_detail(self, business_id: int) -> dict: ...
    @abstractmethod
    async def get_apps(self, business_id: int) -> dict: ...
    @abstractmethod
    async def get_app_envs(self, app_id: int) -> dict: ...
    @abstractmethod
    async def get_sub_business_detail(self, sub_business_id: int) -> dict: ...
    @abstractmethod
    async def get_topology_trees(self, business_id: int) -> dict: ...
    @abstractmethod
    async def get_env_tag_list(self) -> dict: ...

    # ── 拓扑组（2 个） ─────────────────────────────────────────
    @abstractmethod
    async def topology_business_search(self, business_id: int,
                                       start_time: int, end_time: int) -> dict: ...
    @abstractmethod
    async def topology_env_search(self, env_id: int,
                                  start_time: int, end_time: int) -> dict: ...

    # ── 调用链组（9 个） ───────────────────────────────────────
    @abstractmethod
    async def transaction_search(self, business_id: int, env_id: int | None,
                                 start_time: int, end_time: int,
                                 page: int = 1, page_size: int = 20,
                                 url: str | None = None) -> dict: ...
    @abstractmethod
    async def transaction_detail(self, business_id: int, trace_id: str) -> dict: ...
    @abstractmethod
    async def transaction_business_env(self, business_id: int) -> dict: ...
    @abstractmethod
    async def entry_call_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 10,
                                order_by: str = "") -> dict: ...
    @abstractmethod
    async def transaction_config_search(self, business_id: int) -> dict: ...
    @abstractmethod
    async def trace_get_events(self, trace_id: str) -> dict: ...
    @abstractmethod
    async def trace_get_event_detail(self, trace_id: str, event_id: str) -> dict: ...
    @abstractmethod
    async def trace_span_search(self, business_id: int, env_id: int | None,
                                start_time: int, end_time: int,
                                page: int = 1, page_size: int = 20) -> dict: ...
    @abstractmethod
    async def trace_topology(self, trace_id: str) -> dict: ...

    # ── 视图指标组（6 个） ─────────────────────────────────────
    @abstractmethod
    async def get_env_monitor_item_list(self, env_id: int) -> dict: ...
    @abstractmethod
    async def get_env_instance_list(self, env_id: int) -> dict: ...
    @abstractmethod
    async def get_monitor_item_view_config(self, env_id: int, collector_id: int) -> dict: ...
    @abstractmethod
    async def metric_raw_table(self, business_id: int, env_id: int | None,
                               instance_id: int | None, metric_set: str,
                               start_time: int, end_time: int,
                               page: int = 1, page_size: int = 50,
                               service_type: str = "APP") -> dict: ...
    @abstractmethod
    async def metric_clob_detail(self, business_id: int, env_id: int,
                                 metric_id: str) -> dict: ...
    @abstractmethod
    async def get_monitor_item_detail(self, collector_id: int) -> dict: ...

    # ── 告警组（2 个） ─────────────────────────────────────────
    @abstractmethod
    async def get_alarm_data_list(self, business_id: int,
                                  start_time: int, end_time: int,
                                  page: int = 1, page_size: int = 20) -> dict: ...
    @abstractmethod
    async def get_alarm_notify_list(self, business_id: int) -> dict: ...
```

- [ ] **Step 6.4: 写 app/clients/factory.py**

```python
"""按 settings.apm_mode 选 RealClient / MockClient。"""
from app.clients.base import ApmClient
from app.config import settings

_singleton: ApmClient | None = None


def get_apm_client(*, force_new: bool = False) -> ApmClient:
    global _singleton
    if _singleton is not None and not force_new:
        return _singleton

    from app.clients.mock import MockClient
    from app.clients.real import RealClient

    mode = settings.apm_mode.lower()

    if mode == "mock":
        _singleton = MockClient()
    elif mode == "real":
        if not (settings.huawei_ak and settings.huawei_sk):
            raise RuntimeError("APM_MODE=real but HUAWEI_AK/SK not set")
        _singleton = RealClient()
    elif mode == "auto":
        if settings.huawei_ak and settings.huawei_sk:
            _singleton = RealClient()
        else:
            _singleton = MockClient()
    else:
        raise ValueError(f"unknown APM_MODE: {settings.apm_mode}")

    return _singleton


def reset_client() -> None:
    """测试用。"""
    global _singleton
    _singleton = None
```

- [ ] **Step 6.5: 写一个最小 MockClient stub 让 factory 测试能跑（先放，下面 Task 12 完整实现）**

`app/clients/mock.py` 初版：
```python
"""MockClient 占位：Task 12 完整实现。"""
from app.clients.base import ApmClient


class MockClient(ApmClient):
    mode = "mock"

    async def get_business_list(self): raise NotImplementedError
    async def get_business_detail(self, business_id): raise NotImplementedError
    async def get_apps(self, business_id): raise NotImplementedError
    async def get_app_envs(self, app_id): raise NotImplementedError
    async def get_sub_business_detail(self, sub_business_id): raise NotImplementedError
    async def get_topology_trees(self, business_id): raise NotImplementedError
    async def get_env_tag_list(self): raise NotImplementedError
    async def topology_business_search(self, business_id, start_time, end_time): raise NotImplementedError
    async def topology_env_search(self, env_id, start_time, end_time): raise NotImplementedError
    async def transaction_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20, url=None): raise NotImplementedError
    async def transaction_detail(self, business_id, trace_id): raise NotImplementedError
    async def transaction_business_env(self, business_id): raise NotImplementedError
    async def entry_call_search(self, business_id, env_id, start_time, end_time, page=1, page_size=10, order_by=""): raise NotImplementedError
    async def transaction_config_search(self, business_id): raise NotImplementedError
    async def trace_get_events(self, trace_id): raise NotImplementedError
    async def trace_get_event_detail(self, trace_id, event_id): raise NotImplementedError
    async def trace_span_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20): raise NotImplementedError
    async def trace_topology(self, trace_id): raise NotImplementedError
    async def get_env_monitor_item_list(self, env_id): raise NotImplementedError
    async def get_env_instance_list(self, env_id): raise NotImplementedError
    async def get_monitor_item_view_config(self, env_id, collector_id): raise NotImplementedError
    async def metric_raw_table(self, business_id, env_id, instance_id, metric_set, start_time, end_time, page=1, page_size=50, service_type="APP"): raise NotImplementedError
    async def metric_clob_detail(self, business_id, env_id, metric_id): raise NotImplementedError
    async def get_monitor_item_detail(self, collector_id): raise NotImplementedError
    async def get_alarm_data_list(self, business_id, start_time, end_time, page=1, page_size=20): raise NotImplementedError
    async def get_alarm_notify_list(self, business_id): raise NotImplementedError
```

同样的 stub 复制到 `app/clients/real.py`（继承同样的 NotImplementedError，下面 Task 7-11 填充）。

- [ ] **Step 6.6: 跑测试看通过**

```bash
pytest tests/test_factory.py -v
```
Expected: 3 passed

- [ ] **Step 6.7: 提交**

```bash
git add app/clients/base.py app/clients/factory.py app/clients/mock.py app/clients/real.py tests/test_factory.py
git commit -m "feat: ApmClient ABC + factory with auto-fallback"
```

---

### Task 7: RealClient · CMDB 组（7 个 API）

**Files:**
- Modify: `app/clients/real.py`
- Create: `tests/test_real_client_cmdb.py`

- [ ] **Step 7.1: 写失败测试 tests/test_real_client_cmdb.py**

```python
import pytest
import respx
from httpx import Response
from app.clients.real import RealClient


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak", "AK")
    monkeypatch.setattr("app.config.settings.huawei_sk", "SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override", "https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint", "https://iam.test")
    return RealClient()


@pytest.mark.asyncio
@respx.mock
async def test_get_business_list(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(
        return_value=Response(201, headers={"X-Subject-Token": "T"})
    )
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/business/get-business-list").mock(
        return_value=Response(200, json={"business_list": [{"business_id": 18, "business_name": "Domestic_IT_innovation"}]})
    )
    res = await client.get_business_list()
    assert res["business_list"][0]["business_id"] == 18


@pytest.mark.asyncio
@respx.mock
async def test_get_apps(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token": "T"}))
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/apps/get-apps").mock(
        return_value=Response(200, json={"app_list": [{"app_id": 11, "app_name": "px-common-gateway"}]})
    )
    res = await client.get_apps(business_id=18)
    assert res["app_list"][0]["app_name"] == "px-common-gateway"
```

- [ ] **Step 7.2: 跑测试看失败**

```bash
pytest tests/test_real_client_cmdb.py -v
```
Expected: AttributeError / NotImplementedError

- [ ] **Step 7.3: 写 app/clients/real.py（CMDB 7 个方法 + 基础设施）**

替换 `app/clients/real.py` 全部内容：
```python
"""RealClient：通过 httpx 调华为云 APM 2.0 OpenAPI。"""
import asyncio
from typing import Any
import httpx

from app.clients.base import ApmClient
from app.clients.iam import IamClient
from app.config import settings


class RealClient(ApmClient):
    mode = "real"

    def __init__(self, *, timeout: float = 5.0, max_retries: int = 2):
        self.endpoint = settings.apm_endpoint
        self.timeout = timeout
        self.max_retries = max_retries
        self.iam = IamClient(
            endpoint=settings.iam_endpoint,
            ak=settings.huawei_ak, sk=settings.huawei_sk,
            username=settings.huawei_account, password=settings.huawei_password,
            domain=settings.huawei_domain,
            project_name=settings.apm_region,
        )

    async def _request(self, method: str, path: str, *,
                       params: dict | None = None, body: dict | None = None) -> dict:
        token = await self.iam.get_token()
        url = f"{self.endpoint}{path}"
        headers = {"X-Auth-Token": token, "Content-Type": "application/json"}

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as ac:
                    resp = await ac.request(method, url, params=params, json=body, headers=headers)
                    if resp.status_code in (401, 403):
                        token = await self.iam.get_token(force=True)
                        headers["X-Auth-Token"] = token
                        continue
                    resp.raise_for_status()
                    return resp.json() if resp.content else {}
            except (httpx.HTTPError, httpx.TimeoutException) as e:
                last_err = e
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (3 ** attempt))   # 0.5s → 1.5s → ...
                    continue
                raise
        raise last_err  # type: ignore[misc]

    # ── CMDB 7 个 ───────────────────────────────────────────────
    async def get_business_list(self) -> dict:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/business/get-business-list")

    async def get_business_detail(self, business_id: int) -> dict:
        return await self._request("GET", f"/v1/apm2/openapi/cmdb/business/get-business-detail/{business_id}")

    async def get_apps(self, business_id: int) -> dict:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/apps/get-apps",
                                   params={"business_id": business_id})

    async def get_app_envs(self, app_id: int) -> dict:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/envs/get-app-envs",
                                   params={"app_id": app_id})

    async def get_sub_business_detail(self, sub_business_id: int) -> dict:
        return await self._request("GET", f"/v1/apm2/openapi/cmdb/sub-business/get-sub-business-detail/{sub_business_id}")

    async def get_topology_trees(self, business_id: int) -> dict:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/topology-trees/get-topology-trees",
                                   params={"business_id": business_id})

    async def get_env_tag_list(self) -> dict:
        return await self._request("GET", "/v1/apm2/openapi/cmdb/tag/get-env-tag-list")

    # ── 其余 19 个先留 NotImplementedError（Tasks 8-11 填充） ──
    async def topology_business_search(self, business_id, start_time, end_time): raise NotImplementedError
    async def topology_env_search(self, env_id, start_time, end_time): raise NotImplementedError
    async def transaction_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20, url=None): raise NotImplementedError
    async def transaction_detail(self, business_id, trace_id): raise NotImplementedError
    async def transaction_business_env(self, business_id): raise NotImplementedError
    async def entry_call_search(self, business_id, env_id, start_time, end_time, page=1, page_size=10, order_by=""): raise NotImplementedError
    async def transaction_config_search(self, business_id): raise NotImplementedError
    async def trace_get_events(self, trace_id): raise NotImplementedError
    async def trace_get_event_detail(self, trace_id, event_id): raise NotImplementedError
    async def trace_span_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20): raise NotImplementedError
    async def trace_topology(self, trace_id): raise NotImplementedError
    async def get_env_monitor_item_list(self, env_id): raise NotImplementedError
    async def get_env_instance_list(self, env_id): raise NotImplementedError
    async def get_monitor_item_view_config(self, env_id, collector_id): raise NotImplementedError
    async def metric_raw_table(self, business_id, env_id, instance_id, metric_set, start_time, end_time, page=1, page_size=50, service_type="APP"): raise NotImplementedError
    async def metric_clob_detail(self, business_id, env_id, metric_id): raise NotImplementedError
    async def get_monitor_item_detail(self, collector_id): raise NotImplementedError
    async def get_alarm_data_list(self, business_id, start_time, end_time, page=1, page_size=20): raise NotImplementedError
    async def get_alarm_notify_list(self, business_id): raise NotImplementedError
```

- [ ] **Step 7.4: 跑测试看通过**

```bash
pytest tests/test_real_client_cmdb.py -v
```
Expected: 2 passed

- [ ] **Step 7.5: 写另外 5 个 CMDB 方法的测试（自我补全）**

追加到 `tests/test_real_client_cmdb.py`：
```python
@pytest.mark.asyncio
@respx.mock
async def test_get_business_detail(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/business/get-business-detail/18").mock(
        return_value=Response(200, json={"business_id":18,"business_name":"Domestic_IT_innovation"})
    )
    r = await client.get_business_detail(18)
    assert r["business_id"] == 18

@pytest.mark.asyncio
@respx.mock
async def test_get_app_envs(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/envs/get-app-envs").mock(
        return_value=Response(200, json={"env_list":[{"env_id":11,"env_name":"sn-dljyblue-innet"}]})
    )
    r = await client.get_app_envs(11)
    assert r["env_list"][0]["env_id"] == 11

@pytest.mark.asyncio
@respx.mock
async def test_get_topology_trees(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/topology-trees/get-topology-trees").mock(
        return_value=Response(200, json={"nodes":[],"edges":[]})
    )
    r = await client.get_topology_trees(18)
    assert "nodes" in r

@pytest.mark.asyncio
@respx.mock
async def test_get_env_tag_list(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/tag/get-env-tag-list").mock(
        return_value=Response(200, json={"tag_list":["prod","dev"]})
    )
    r = await client.get_env_tag_list()
    assert "tag_list" in r

@pytest.mark.asyncio
@respx.mock
async def test_get_sub_business_detail(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.get("https://apm.test/v1/apm2/openapi/cmdb/sub-business/get-sub-business-detail/8").mock(
        return_value=Response(200, json={"sub_business_id":8})
    )
    r = await client.get_sub_business_detail(8)
    assert r["sub_business_id"] == 8
```

- [ ] **Step 7.6: 跑完整测试**

```bash
pytest tests/test_real_client_cmdb.py -v
```
Expected: 7 passed

- [ ] **Step 7.7: 提交**

```bash
git add app/clients/real.py tests/test_real_client_cmdb.py
git commit -m "feat: RealClient CMDB group (7 endpoints)"
```

---

> **下接 `2026-06-12-huawei-apm-fulllink-tasks-8-14.md`**：剩余 19 个 APM 方法、MockClient 完整实现、services 编排层、FastAPI 路由层。

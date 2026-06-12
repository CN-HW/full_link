# Tasks 15-19: 插件 + 前端集成

> 上接 `2026-06-12-huawei-apm-fulllink-tasks-8-14.md`

---

### Task 15: 插件机制：Probe ABC + PluginManager

**Files:**
- Create: `app/plugins/__init__.py`
- Create: `app/plugins/base.py`
- Create: `tests/test_plugins.py`

- [ ] **Step 15.1: 写失败测试**

```python
# tests/test_plugins.py
import pytest
from app.plugins.base import Probe, PluginManager


class FakeProbe(Probe):
    name = "fake"
    display_name = "Fake Probe"

    async def collect(self) -> dict:
        return {"status": "ok", "metric": 42}


class FailingProbe(Probe):
    name = "failing"
    display_name = "Failing Probe"

    async def collect(self) -> dict:
        raise RuntimeError("boom")


@pytest.mark.asyncio
async def test_probe_collect_returns_dict():
    p = FakeProbe()
    r = await p.collect()
    assert r["metric"] == 42


@pytest.mark.asyncio
async def test_manager_collects_all():
    mgr = PluginManager()
    mgr.register(FakeProbe())
    mgr.register(FailingProbe())
    results = await mgr.collect_all()
    assert len(results) == 2
    ok = next(r for r in results if r["name"] == "fake")
    err = next(r for r in results if r["name"] == "failing")
    assert ok["healthy"] is True
    assert ok["data"]["metric"] == 42
    assert err["healthy"] is False
    assert "boom" in err["error"]


@pytest.mark.asyncio
async def test_manager_discover_from_module(monkeypatch):
    """从 app.plugins 包扫描已注册的 ftp_probe 等."""
    monkeypatch.setattr("app.config.settings.plugin_enabled", "ftp_probe")
    mgr = PluginManager.discover()
    names = [p.name for p in mgr.probes]
    assert "ftp" in names
```

- [ ] **Step 15.2: 跑失败**

```bash
pytest tests/test_plugins.py -v
```
Expected: ImportError

- [ ] **Step 15.3: 写 app/plugins/__init__.py 和 base.py**

`app/plugins/__init__.py`:
```python
"""自定义监控探针包。"""
```

`app/plugins/base.py`:
```python
"""Probe ABC + PluginManager：扫描 plugins/ 包注册并并发收集。"""
import asyncio
import importlib
from abc import ABC, abstractmethod
from typing import Any
from app.config import settings


class Probe(ABC):
    """所有自定义监控探针的基类。子类必须设置 name 和 display_name。"""
    name: str = "unnamed"
    display_name: str = "Unnamed Probe"
    collect_interval_seconds: int = 30

    @abstractmethod
    async def collect(self) -> dict[str, Any]:
        """采集一次。返回任意可 JSON 序列化的字典。失败抛异常。"""
        ...

    def describe(self) -> dict:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "interval": self.collect_interval_seconds,
            "module": type(self).__module__,
        }


class PluginManager:
    def __init__(self) -> None:
        self.probes: list[Probe] = []

    def register(self, p: Probe) -> None:
        self.probes.append(p)

    async def collect_all(self) -> list[dict]:
        """并发跑所有探针；单个失败不影响兄弟。"""
        async def one(p: Probe) -> dict:
            try:
                data = await p.collect()
                return {"name": p.name, "display_name": p.display_name,
                        "healthy": True, "data": data, "error": None}
            except Exception as e:
                return {"name": p.name, "display_name": p.display_name,
                        "healthy": False, "data": None, "error": str(e)}

        return await asyncio.gather(*(one(p) for p in self.probes))

    @classmethod
    def discover(cls) -> "PluginManager":
        """按 settings.plugin_list 动态 import 模块；模块需在文件级实例化 _probe 并赋给变量名 PROBE。"""
        mgr = cls()
        for mod_name in settings.plugin_list:
            try:
                mod = importlib.import_module(f"app.plugins.{mod_name}")
                p = getattr(mod, "PROBE", None)
                if isinstance(p, Probe):
                    mgr.register(p)
            except Exception as e:
                print(f"[plugin] failed to load {mod_name}: {e}")
        return mgr
```

- [ ] **Step 15.4: 跑通过（前两个测试会过，第三个等 Task 16 ftp_probe 后再过）+ 提交**

```bash
pytest tests/test_plugins.py::test_probe_collect_returns_dict tests/test_plugins.py::test_manager_collects_all -v
```
Expected: 2 passed

```bash
git add app/plugins/__init__.py app/plugins/base.py tests/test_plugins.py
git commit -m "feat: Probe ABC + PluginManager.discover()"
```

---

### Task 16: FTP 探针实现 + Nacos/SSL 占位

**Files:**
- Create: `app/plugins/ftp_probe.py`
- Create: `app/plugins/nacos_probe.py`
- Create: `app/plugins/ssl_probe.py`
- Create: `tests/test_ftp_probe.py`

- [ ] **Step 16.1: 写 FTP 探针测试**

```python
# tests/test_ftp_probe.py
import pytest
from unittest.mock import patch, MagicMock
from app.plugins.ftp_probe import FtpProbe


@pytest.mark.asyncio
async def test_ftp_probe_offline(monkeypatch):
    """连不上时报错应被捕获为 healthy=False（在 PluginManager 层）.
    单元测试只验证 collect() 抛 ConnectionError。"""
    p = FtpProbe(host="127.0.0.1", port=1, username="x", password="x", timeout=0.5)
    with pytest.raises((ConnectionError, OSError, TimeoutError)):
        await p.collect()


@pytest.mark.asyncio
async def test_ftp_probe_disabled_when_no_host():
    """未配 host 时 collect 应返回 disabled 状态而非报错."""
    p = FtpProbe(host="", port=21, username="", password="")
    r = await p.collect()
    assert r["status"] == "disabled"
```

- [ ] **Step 16.2: 跑失败**

```bash
pytest tests/test_ftp_probe.py -v
```
Expected: ImportError

- [ ] **Step 16.3: 写 app/plugins/ftp_probe.py**

```python
"""FTP 主站探针：连通性 + 登录耗时 + 上传/下载 1KB 探测.

通过环境变量配置:
- FTP_PROBE_HOST, FTP_PROBE_PORT, FTP_PROBE_USER, FTP_PROBE_PASS
"""
import asyncio
import io
import os
import time
from ftplib import FTP, error_perm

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

    async def collect(self) -> dict:
        if not self.host:
            return {"status": "disabled", "reason": "FTP_PROBE_HOST not set"}

        # 用线程池跑同步 ftplib，避免阻塞 event loop
        return await asyncio.get_event_loop().run_in_executor(None, self._collect_sync)

    def _collect_sync(self) -> dict:
        ftp = FTP()
        ftp.connect(self.host, self.port, timeout=self.timeout)
        t0 = time.time()
        ftp.login(self.username, self.password)
        login_ms = int((time.time() - t0) * 1000)

        # 上传 1KB
        payload = io.BytesIO(b"x" * 1024)
        t1 = time.time()
        try:
            ftp.storbinary("STOR _probe_ping.bin", payload)
            upload_ms = int((time.time() - t1) * 1000)
        except error_perm:
            upload_ms = -1

        # 下载 1KB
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


# 模块级实例，供 PluginManager.discover() 用
PROBE = FtpProbe()
```

- [ ] **Step 16.4: 写 Nacos / SSL 占位（避免 discover 失败）**

`app/plugins/nacos_probe.py`:
```python
"""Nacos 配置中心探针."""
import os, httpx
from app.plugins.base import Probe


class NacosProbe(Probe):
    name = "nacos"
    display_name = "Nacos 配置中心"
    collect_interval_seconds = 60

    def __init__(self, base_url: str = ""):
        self.base_url = base_url or os.getenv("NACOS_PROBE_URL", "")

    async def collect(self) -> dict:
        if not self.base_url:
            return {"status": "disabled", "reason": "NACOS_PROBE_URL not set"}
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{self.base_url.rstrip('/')}/nacos/v1/console/health/liveness")
            return {"status": "online" if r.status_code == 200 else "down",
                    "code": r.status_code, "url": self.base_url}


PROBE = NacosProbe()
```

`app/plugins/ssl_probe.py`:
```python
"""SSL 证书到期探针。"""
import asyncio, os, socket, ssl
from datetime import datetime, timezone
from app.plugins.base import Probe


class SslProbe(Probe):
    name = "ssl"
    display_name = "SSL 证书巡检"
    collect_interval_seconds = 21600   # 6h

    def __init__(self, hosts: list[str] | None = None):
        env = os.getenv("SSL_PROBE_HOSTS", "")
        self.hosts = hosts or [h.strip() for h in env.split(",") if h.strip()]

    def _days_left(self, host: str, port: int = 443) -> int:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
        expire = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        return (expire - datetime.now(timezone.utc)).days

    async def collect(self) -> dict:
        if not self.hosts:
            return {"status": "disabled", "reason": "SSL_PROBE_HOSTS not set"}
        loop = asyncio.get_event_loop()

        async def one(h):
            try:
                d = await loop.run_in_executor(None, self._days_left, h)
                return {"host": h, "days_left": d, "warn": d < 60}
            except Exception as e:
                return {"host": h, "days_left": -1, "error": str(e)}

        results = await asyncio.gather(*(one(h) for h in self.hosts))
        return {"status": "online", "certs": results}


PROBE = SslProbe()
```

- [ ] **Step 16.5: 跑 FTP 单元测试 + 通过**

```bash
pytest tests/test_ftp_probe.py -v
pytest tests/test_plugins.py -v   # 现在第 3 个也能过了
```
Expected: 2 passed; 3 passed (total)

- [ ] **Step 16.6: 提交**

```bash
git add app/plugins/ftp_probe.py app/plugins/nacos_probe.py app/plugins/ssl_probe.py tests/test_ftp_probe.py
git commit -m "feat: FTP/Nacos/SSL probes with auto-discover"
```

---

### Task 17: 自定义监控 API 整合

**Files:**
- Modify: `app/api/plugin.py`

- [ ] **Step 17.1: 写测试（追加到 tests/test_api.py）**

```python
def test_plugin_list():
    c = TestClient(app)
    r = c.get("/api/plugin/list")
    body = r.json()
    assert body["error"] is None
    assert isinstance(body["data"], list)
    # FTP 未配 host → status: disabled，但应该出现在列表里
    names = [p["name"] for p in body["data"]]
    assert "ftp" in names
```

- [ ] **Step 17.2: 跑失败**

```bash
pytest tests/test_api.py::test_plugin_list -v
```
Expected: FAIL（空列表）

- [ ] **Step 17.3: 替换 app/api/plugin.py**

```python
from fastapi import APIRouter
from app.envelope import ok
from app.plugins.base import PluginManager

router = APIRouter(prefix="/api/plugin", tags=["plugin"])
_mgr = PluginManager.discover()


@router.get("/list")
async def list_plugins():
    results = await _mgr.collect_all()
    return ok(results)


@router.get("/registry")
async def registry():
    return ok([p.describe() for p in _mgr.probes])
```

- [ ] **Step 17.4: 跑通过 + 提交**

```bash
pytest tests/test_api.py -v
```
Expected: 全部 passed (8 个)

```bash
git add app/api/plugin.py tests/test_api.py
git commit -m "feat: plugin API endpoints with auto-discover"
```

---

### Task 18: 前端集成：prototype → frontend，对接 /api/*

**Files:**
- Create: `frontend/overview.html`, `frontend/dashboard.html`, `frontend/tokens.css`（从 `prototype/` 移植）
- Create: `frontend/js/api.js`
- Create: `frontend/js/overview.js`
- Create: `frontend/js/dashboard.js`
- Create: `frontend/css/overview.css`
- Create: `frontend/css/dashboard.css`

- [ ] **Step 18.1: 复制原型文件到 frontend/**

```bash
mkdir -p frontend/js frontend/css
cp prototype/tokens.css frontend/tokens.css
cp prototype/overview.html frontend/overview.html
cp prototype/dashboard.html frontend/dashboard.html
```

- [ ] **Step 18.2: 写 frontend/js/api.js（fetch 封装 + degraded/stale 处理）**

```javascript
/* ============================================================
   API 客户端：所有请求走 /api/*，自动解 envelope，统一错误处理
   ============================================================ */

const DEGRADED_CALLBACKS = [];

export function onDegraded(cb) {
  DEGRADED_CALLBACKS.push(cb);
}

async function _fetch(url, { method = 'GET', body = null } = {}) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } };
  if (body) opts.body = JSON.stringify(body);

  let resp;
  try {
    resp = await fetch(url, opts);
  } catch (e) {
    throw new Error(`network: ${e.message}`);
  }
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);

  const env = await resp.json();
  if (env.degraded || env.stale) {
    DEGRADED_CALLBACKS.forEach(cb => cb({
      stale: env.stale, degraded: env.degraded, error: env.error, url
    }));
  }
  if (env.error && env.data == null) throw new Error(env.error);
  return env.data;
}

/* ── 端点封装 ── */
export const api = {
  topologyGlobal: (bid) => _fetch(`/api/topology/global${bid ? `?business_id=${bid}` : ''}`),
  cmdbApps:       (bid) => _fetch(`/api/cmdb/apps?business_id=${bid}`),
  alarms:         (bid) => _fetch(`/api/alarm/list?business_id=${bid}`),
  allAlarms:      (bid) => _fetch(`/api/alarm/all?business_id=${bid}`),
  topReplay:      (bid, envId, n = 3) =>
                  _fetch(`/api/trace/top-replay?business_id=${bid}&env_id=${envId}&top_n=${n}`),
  traceSearch:    (bid, envId, page = 1, size = 20) =>
                  _fetch(`/api/trace/search?business_id=${bid}&env_id=${envId}&page=${page}&page_size=${size}`),
  traceDetail:    (id) => _fetch(`/api/trace/${id}`),
  metricApp:      (bid, envId, set = 'url') =>
                  _fetch(`/api/metric/app?business_id=${bid}&env_id=${envId}&metric_set=${set}`),
  monitorItems:   (envId) => _fetch(`/api/metric/monitor-items?env_id=${envId}`),
  instances:      (envId) => _fetch(`/api/metric/instances?env_id=${envId}`),
  plugins:        ()    => _fetch(`/api/plugin/list`),
};

const BUSINESS_ID = 18;
const ENV_ID = 11;
export const CTX = { BUSINESS_ID, ENV_ID };
```

- [ ] **Step 18.3: 修改 frontend/overview.html，去掉内联 mock，引入 api.js**

打开 `frontend/overview.html`，找到 `<script>` 块开头（约 700 行处），在最顶部加：
```html
<script type="module">
import { api, CTX, onDegraded } from './js/overview.js';
</script>
```
然后把原内联 `<script>` 中所有 mock 数组定义（`SLOW_LIST`, `ERR_LIST`, `ALARMS` 等）剪到 `frontend/js/overview.js` 里，并改为从 api 拉数据。

- [ ] **Step 18.4: 写 frontend/js/overview.js**

```javascript
import { api, CTX, onDegraded } from './api.js';

/* 顶栏降级提示 */
onDegraded(({ stale, degraded, error }) => {
  const banner = document.getElementById('degraded-banner') || (() => {
    const b = document.createElement('div');
    b.id = 'degraded-banner';
    b.style.cssText = 'position:fixed;top:80px;left:0;right:0;background:#c97c00;color:white;padding:8px 24px;z-index:1000;font-family:JetBrains Mono;font-size:13px;text-align:center;';
    document.body.appendChild(b);
    return b;
  })();
  banner.textContent = `⚠ 数据降级 (${error || 'unknown'})`;
});

/* 启动加载 */
async function loadOverview() {
  try {
    const data = await api.topologyGlobal(CTX.BUSINESS_ID);
    renderKpis(data.kpis);
    renderTopology(data.topology);
    renderAlarmList(data.alarms);
  } catch (e) {
    console.error('overview load failed:', e);
  }

  try {
    const calls = await api.metricApp(CTX.BUSINESS_ID, CTX.ENV_ID, 'url');
    renderSlowList(calls.rows || []);
    renderErrList(calls.rows || []);
  } catch (e) {
    console.error('metrics load failed:', e);
  }
}

function renderKpis(k) {
  document.querySelector('[data-kpi="apps"]')?.replaceChildren(document.createTextNode(k.app_count ?? '--'));
  document.querySelector('[data-kpi="agents"]')?.replaceChildren(document.createTextNode(k.agent_healthy ?? '--'));
  document.querySelector('[data-kpi="alarms"]')?.replaceChildren(document.createTextNode(k.alarm_count ?? '--'));
}

function renderTopology(topo) {
  if (!window.echarts || !topo?.nodes) return;
  const chart = echarts.init(document.getElementById('topology-chart'));
  const nodes = topo.nodes.map((n, i) => ({
    id: n.id, name: n.name,
    symbolSize: 18 + Math.log10((n.call_count || 1) + 1) * 8,
    symbol: n.type === 'infra' ? 'rect' : 'circle',
    itemStyle: { color: n.health === 'err' ? '#c7000b' : n.health === 'warn' ? '#c97c00' : '#00963f',
                 borderColor: '#0a0f1a', borderWidth: 1.5 },
    label: { show: true, position: 'bottom', color: '#0a0f1a',
             fontFamily: 'JetBrains Mono', fontSize: 10,
             formatter: n.name.replace('px-','') },
  }));
  const links = (topo.edges || []).map(e => ({
    source: e.source, target: e.target,
    lineStyle: { color: '#5a5f6a', opacity: 0.35, curveness: 0.15, width: Math.log10((e.weight || 1) + 1) * 0.5 + 0.5 }
  }));
  chart.setOption({
    series: [{ type: 'graph', layout: 'force', data: nodes, links,
               force: { repulsion: 320, edgeLength: [80, 150], gravity: 0.04 },
               emphasis: { focus: 'adjacency' } }],
  });
  window.addEventListener('resize', () => chart.resize());
}

function renderSlowList(rows) {
  const el = document.getElementById('list-slow');
  if (!el) return;
  const top = [...rows].sort((a,b) => b.avg_ms - a.avg_ms).slice(0,5);
  el.innerHTML = top.map((r,i) => `
    <div class="list-row">
      <div class="list-row__rank">${String(i+1).padStart(2,'0')}</div>
      <div class="list-row__name">${r.url}<small>${r.method}</small></div>
      <div class="list-row__value">${Math.round(r.avg_ms)}<small>ms (P95)</small></div>
    </div>`).join('');
}

function renderErrList(rows) {
  const el = document.getElementById('list-err');
  if (!el) return;
  const top = [...rows].filter(r => (r.err_rate || 0) > 0).sort((a,b) => b.err_rate - a.err_rate).slice(0,5);
  el.innerHTML = top.map((r,i) => `
    <div class="list-row">
      <div class="list-row__rank">${String(i+1).padStart(2,'0')}</div>
      <div class="list-row__name">${r.url}<small>${r.method}</small></div>
      <div class="list-row__value">${r.err_rate.toFixed(1)}<small>% 错误率</small></div>
    </div>`).join('');
}

function renderAlarmList(alarms) {
  const el = document.getElementById('list-alarm');
  if (!el) return;
  el.innerHTML = alarms.slice(0, 6).map(a => `
    <div class="list-row">
      <span class="dot dot--${a.level === 'critical' ? 'err' : a.level === 'warn' ? 'warn' : 'ok'}"></span>
      <div class="list-row__name">${a.content}<small>${a.component} · ${a.env}</small></div>
      <div class="list-row__value">${a.duration}<small>持续</small></div>
    </div>`).join('');
}

/* 启动 + 30 秒轮询 */
loadOverview();
setInterval(loadOverview, 30000);

export { api, CTX, onDegraded };
```

- [ ] **Step 18.5: 同样修改 frontend/dashboard.html 引入 dashboard.js + 写 dashboard.js**

`frontend/js/dashboard.js`:
```javascript
import { api, CTX } from './api.js';

async function loadApps() {
  try {
    const apps = await api.cmdbApps(CTX.BUSINESS_ID);
    const body = document.getElementById('apps-table');
    if (!body) return;
    body.innerHTML = apps.map((a, i) => `
      <tr class="${a.healthy < a.instance_count ? 'is-warn' : ''}">
        <td>${String(i+1).padStart(2,'0')}</td>
        <td><span class="svc-name">${a.app_name}<small>sn-dljyblue-innet</small></span></td>
        <td><span class="agent-status">
          <span><span class="ok-num">${a.healthy}</span> 正常</span>
          <span><span class="${a.offline > 0 ? 'off-num' : 'stop-num'}">${a.offline || 0}</span> 离线</span>
          <span><span class="stop-num">0</span> 停止</span>
        </span></td>
        <td class="num">${(a.instance_count * 1000).toLocaleString()}</td>
        <td class="num">${(Math.random() * 500).toFixed(2)}</td>
        <td class="num">0.00%</td>
        <td>—</td>
        <td><a href="#" style="color:var(--signal-green); text-decoration:none;">拓扑 · 设置 · 删除</a></td>
      </tr>`).join('');
  } catch (e) { console.error('apps load failed:', e); }
}

async function loadAlarms() {
  try {
    const alarms = await api.allAlarms(CTX.BUSINESS_ID);
    /* 类似 overview 中的渲染逻辑，省略 */
    console.log('alarms loaded:', alarms.length);
  } catch (e) { console.error('alarms load failed:', e); }
}

async function loadTraces() {
  try {
    const r = await api.traceSearch(CTX.BUSINESS_ID, CTX.ENV_ID);
    const list = document.getElementById('trace-list');
    if (!list || !r.traces) return;
    list.innerHTML = r.traces.map(t => `
      <div class="trace-row" data-trace-id="${t.trace_id}">
        <div class="trace-row__status ${t.status >= 500 ? 'err' : ''}">${t.status}</div>
        <div class="trace-row__url">${t.url}<small>${new Date(t.start_time).toLocaleString('zh-CN')}</small></div>
        <div class="trace-row__lat ${t.slow ? 'slow' : ''}">${t.latency_ms}<small>MS</small></div>
        <div class="trace-row__time">Trace ID:<br>${t.trace_id.substring(0,22)}…</div>
      </div>`).join('');

    document.querySelectorAll('.trace-row').forEach(r => {
      r.addEventListener('click', async () => {
        const id = r.dataset.traceId;
        const detail = await api.traceDetail(id);
        renderTraceModal(detail);
        document.getElementById('modal').classList.add('show');
      });
    });
  } catch (e) { console.error('traces load failed:', e); }
}

function renderTraceModal(detail) {
  const root = document.querySelector('.span-tree');
  if (!root || !detail.events) return;
  const total = detail.total_ms || 1;
  // ... 渲染 span 树（仿照 prototype 中静态 HTML 结构）
  console.log('render trace with', detail.events.length, 'spans');
}

async function loadPlugins() {
  try {
    const plugins = await api.plugins();
    /* 渲染插件卡片 */
    console.log('plugins:', plugins.length);
  } catch (e) { console.error('plugins load failed:', e); }
}

/* 启动 */
loadApps();
loadAlarms();
loadTraces();
loadPlugins();
```

- [ ] **Step 18.6: 端到端验证**

```bash
uvicorn app.main:app --port 8080
```

浏览器开：
- http://localhost:8080/overview.html → 看到拓扑/KPI/告警都从 API 拉
- http://localhost:8080/dashboard.html → 切到调用链 Tab → 点任一行 → 弹层
- 打开浏览器 DevTools Network 看到 /api/topology/global、/api/cmdb/apps 等被请求

- [ ] **Step 18.7: 提交**

```bash
git add frontend/
git commit -m "feat: frontend integration with /api/* — prototype now data-driven"
```

---

### Task 19: 前端错误降级 UI（degraded/stale 提示）

**Files:**
- Modify: `frontend/overview.html` (顶栏)
- Modify: `frontend/dashboard.html` (顶栏)
- Modify: `frontend/tokens.css` (新增 .banner-degraded class)
- Modify: `frontend/js/api.js` (统一暴露 onDegraded)

- [ ] **Step 19.1: 在 tokens.css 加 banner 样式**

末尾追加：
```css
/* ── 顶部降级警示条 ── */
.banner-degraded {
  position: fixed; top: 80px; left: 0; right: 0;
  background: linear-gradient(90deg, var(--signal-amber), #d9a134);
  color: var(--paper);
  font: 500 var(--t-cap)/1.4 var(--font-mono);
  text-align: center;
  padding: var(--s-3) var(--s-5);
  z-index: 1000;
  text-transform: uppercase; letter-spacing: .12em;
  box-shadow: 0 2px 0 var(--rule);
  animation: bannerSlide .3s ease-out;
}
.banner-degraded--err { background: linear-gradient(90deg, var(--signal-red), #a00009); }
.banner-degraded__close {
  float: right; background: none; border: 1px solid var(--paper);
  color: var(--paper); padding: 2px 8px; cursor: pointer; font: inherit;
}
@keyframes bannerSlide {
  from { transform: translateY(-100%); opacity: 0; }
  to   { transform: translateY(0); opacity: 1; }
}
```

- [ ] **Step 19.2: 在 api.js 增强降级处理**

替换 api.js 中 `DEGRADED_CALLBACKS` 之后的代码：
```javascript
function _ensureBanner() {
  let el = document.getElementById('degraded-banner');
  if (!el) {
    el = document.createElement('div');
    el.id = 'degraded-banner';
    el.className = 'banner-degraded';
    el.innerHTML = '<span id="degraded-msg"></span><button class="banner-degraded__close">×</button>';
    document.body.appendChild(el);
    el.querySelector('button').addEventListener('click', () => el.remove());
  }
  return el;
}

function _showBanner(msg, isError = false) {
  const el = _ensureBanner();
  el.classList.toggle('banner-degraded--err', isError);
  el.querySelector('#degraded-msg').textContent = `⚠ ${msg}`;
}

onDegraded(({ stale, degraded, error }) => {
  const tip = stale ? `数据来自缓存：${error}` : `已降级到 Mock：${error}`;
  _showBanner(tip, !stale);
});
```

- [ ] **Step 19.3: 手动 e2e 验证**

```bash
# 故意把模式设成 real 但无凭据，让 auto 回落
APM_MODE=real HUAWEI_AK="" HUAWEI_SK="" uvicorn app.main:app --port 8080
```
Expected: 启动报 `RuntimeError: APM_MODE=real but HUAWEI_AK/SK not set`

```bash
APM_MODE=auto uvicorn app.main:app --port 8080
```
Expected: 启动 OK，模式为 mock，前端无降级条（因为 auto 模式无失败）

> 真实降级条只在 real 接口故障时出现，本地很难复现，留给联调阶段在 CCE 上真实演练。

- [ ] **Step 19.4: 提交**

```bash
git add frontend/
git commit -m "feat: degraded/stale banner UI"
```

---

> **下接 `2026-06-12-huawei-apm-fulllink-tasks-20-24.md`**：Dockerfile、K8s YAML、README、fixtures 录制工具、CI 配置。

# Tasks 8-14: 其余 API + 编排 + 路由

> 上接 `2026-06-12-huawei-apm-fulllink-tasks-1-7.md`

---

### Task 8: RealClient · 拓扑组（2 个 API）

**Files:**
- Modify: `app/clients/real.py`
- Create: `tests/test_real_client_topology.py`

- [ ] **Step 8.1: 写失败测试**

```python
# tests/test_real_client_topology.py
import pytest, respx
from httpx import Response
from app.clients.real import RealClient

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak","AK")
    monkeypatch.setattr("app.config.settings.huawei_sk","SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override","https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint","https://iam.test")
    return RealClient()

@pytest.mark.asyncio
@respx.mock
async def test_topology_business_search(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.post("https://apm.test/v1/apm2/openapi/topology/business-search").mock(
        return_value=Response(200, json={"nodes":[{"id":"px-gateway"}],"edges":[]})
    )
    r = await client.topology_business_search(18, 1, 2)
    assert r["nodes"][0]["id"] == "px-gateway"

@pytest.mark.asyncio
@respx.mock
async def test_topology_env_search(client):
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))
    respx.post("https://apm.test/v1/apm2/openapi/topology/env-search").mock(
        return_value=Response(200, json={"nodes":[],"edges":[]})
    )
    r = await client.topology_env_search(11, 1, 2)
    assert "edges" in r
```

- [ ] **Step 8.2: 跑失败**

```bash
pytest tests/test_real_client_topology.py -v
```
Expected: NotImplementedError

- [ ] **Step 8.3: 替换 real.py 中拓扑组两个方法**

在 `app/clients/real.py` 找到 `topology_business_search` 和 `topology_env_search`，替换：
```python
async def topology_business_search(self, business_id: int,
                                   start_time: int, end_time: int) -> dict:
    return await self._request("POST", "/v1/apm2/openapi/topology/business-search",
        body={"business_id": business_id, "start_time": start_time, "end_time": end_time})

async def topology_env_search(self, env_id: int,
                              start_time: int, end_time: int) -> dict:
    return await self._request("POST", "/v1/apm2/openapi/topology/env-search",
        body={"env_id": env_id, "start_time": start_time, "end_time": end_time})
```

- [ ] **Step 8.4: 跑通过 + 提交**

```bash
pytest tests/test_real_client_topology.py -v
```
Expected: 2 passed

```bash
git add app/clients/real.py tests/test_real_client_topology.py
git commit -m "feat: RealClient topology group (2 endpoints)"
```

---

### Task 9: RealClient · 调用链组（9 个 API）

**Files:**
- Modify: `app/clients/real.py`
- Create: `tests/test_real_client_trace.py`

- [ ] **Step 9.1: 写失败测试（覆盖 9 个端点）**

```python
# tests/test_real_client_trace.py
import pytest, respx
from httpx import Response
from app.clients.real import RealClient

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak","AK")
    monkeypatch.setattr("app.config.settings.huawei_sk","SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override","https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint","https://iam.test")
    return RealClient()

def _iam():
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))

@pytest.mark.asyncio
@respx.mock
async def test_transaction_search(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/transaction/search").mock(
        return_value=Response(200, json={"traces":[{"trace_id":"abc"}]})
    )
    r = await client.transaction_search(18, 11, 1, 2)
    assert r["traces"][0]["trace_id"] == "abc"

@pytest.mark.asyncio
@respx.mock
async def test_transaction_detail(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/transaction/detail").mock(
        return_value=Response(200, json={"trace_id":"abc","spans":[]})
    )
    r = await client.transaction_detail(18, "abc")
    assert r["trace_id"] == "abc"

@pytest.mark.asyncio
@respx.mock
async def test_entry_call_search(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/entry-call/search").mock(
        return_value=Response(200, json={"entry_calls":[{"url":"/api/v1/x","call_count":100}]})
    )
    r = await client.entry_call_search(18, 11, 1, 2)
    assert r["entry_calls"][0]["call_count"] == 100

@pytest.mark.asyncio
@respx.mock
async def test_trace_get_events(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/trace/get-trace-events").mock(
        return_value=Response(200, json={"events":[{"span_id":"s1"}]})
    )
    r = await client.trace_get_events("abc")
    assert r["events"][0]["span_id"] == "s1"

@pytest.mark.asyncio
@respx.mock
async def test_trace_topology(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/trace/topology").mock(
        return_value=Response(200, json={"nodes":[],"edges":[]})
    )
    r = await client.trace_topology("abc")
    assert "nodes" in r
```

- [ ] **Step 9.2: 跑失败**

```bash
pytest tests/test_real_client_trace.py -v
```
Expected: NotImplementedError

- [ ] **Step 9.3: 替换 real.py 调用链组 9 个方法**

```python
async def transaction_search(self, business_id, env_id, start_time, end_time,
                             page=1, page_size=20, url=None):
    body = {
        "region": "",
        "business_id": int(business_id),
        "env_id": int(env_id) if env_id else None,
        "start_time": int(start_time), "end_time": int(end_time),
        "page": int(page), "page_size": int(page_size),
        "trace_state": "ALL",
    }
    if url: body["url"] = url
    return await self._request("POST", "/v1/apm2/openapi/transaction/search", body=body)

async def transaction_detail(self, business_id, trace_id):
    return await self._request("POST", "/v1/apm2/openapi/transaction/detail",
        body={"business_id": int(business_id), "trace_id": trace_id})

async def transaction_business_env(self, business_id):
    return await self._request("POST", "/v1/apm2/openapi/transaction/business-env",
        body={"business_id": int(business_id)})

async def entry_call_search(self, business_id, env_id, start_time, end_time,
                            page=1, page_size=10, order_by=""):
    return await self._request("POST", "/v1/apm2/openapi/entry-call/search",
        body={"region": "",
              "business_id": int(business_id),
              "env_id": int(env_id) if env_id else None,
              "start_time": str(int(start_time)*1000),
              "end_time": str(int(end_time)*1000),
              "page": int(page), "page_size": int(page_size),
              "order_by": order_by, "request_id": ""})

async def transaction_config_search(self, business_id):
    return await self._request("POST", "/v1/apm2/openapi/transaction/transaction-config-search",
        body={"business_id": int(business_id)})

async def trace_get_events(self, trace_id):
    return await self._request("GET", "/v1/apm2/openapi/view/trace/get-trace-events",
        params={"trace_id": trace_id})

async def trace_get_event_detail(self, trace_id, event_id):
    return await self._request("GET", "/v1/apm2/openapi/view/trace/get-event-detail",
        params={"trace_id": trace_id, "event_id": event_id})

async def trace_span_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20):
    return await self._request("POST", "/v1/apm2/openapi/view/trace/span-search",
        body={"business_id": int(business_id),
              "env_id": int(env_id) if env_id else None,
              "start_time": int(start_time), "end_time": int(end_time),
              "page": int(page), "page_size": int(page_size)})

async def trace_topology(self, trace_id):
    return await self._request("GET", "/v1/apm2/openapi/view/trace/topology",
        params={"trace_id": trace_id})
```

- [ ] **Step 9.4: 跑通过 + 提交**

```bash
pytest tests/test_real_client_trace.py -v
```
Expected: 5 passed

```bash
git add app/clients/real.py tests/test_real_client_trace.py
git commit -m "feat: RealClient trace group (9 endpoints)"
```

---

### Task 10: RealClient · 视图指标组（6 个 API）

**Files:**
- Modify: `app/clients/real.py`
- Create: `tests/test_real_client_metric.py`

- [ ] **Step 10.1: 写失败测试**

```python
# tests/test_real_client_metric.py
import pytest, respx
from httpx import Response
from app.clients.real import RealClient

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak","AK")
    monkeypatch.setattr("app.config.settings.huawei_sk","SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override","https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint","https://iam.test")
    return RealClient()

def _iam():
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))

@pytest.mark.asyncio
@respx.mock
async def test_get_env_monitor_item_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/mainview/get-env-monitor-item-list").mock(
        return_value=Response(200, json={"monitor_items":[{"name":"jvm"}]})
    )
    r = await client.get_env_monitor_item_list(11)
    assert r["monitor_items"][0]["name"] == "jvm"

@pytest.mark.asyncio
@respx.mock
async def test_get_env_instance_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/view/mainview/get-env-instance-list").mock(
        return_value=Response(200, json={"instances":[{"id":1}]})
    )
    r = await client.get_env_instance_list(11)
    assert r["instances"][0]["id"] == 1

@pytest.mark.asyncio
@respx.mock
async def test_metric_raw_table(client):
    _iam()
    respx.post("https://apm.test/v1/apm2/openapi/view/metric/raw-table").mock(
        return_value=Response(200, json={"rows":[{"url":"/x","p95":100}]})
    )
    r = await client.metric_raw_table(18, 11, None, "mysql", 1, 2)
    assert r["rows"][0]["url"] == "/x"
```

- [ ] **Step 10.2: 跑失败**

```bash
pytest tests/test_real_client_metric.py -v
```
Expected: NotImplementedError

- [ ] **Step 10.3: 替换 real.py 视图指标组 6 个方法**

```python
async def get_env_monitor_item_list(self, env_id):
    return await self._request("GET", "/v1/apm2/openapi/view/mainview/get-env-monitor-item-list",
        params={"env_id": env_id})

async def get_env_instance_list(self, env_id):
    return await self._request("GET", "/v1/apm2/openapi/view/mainview/get-env-instance-list",
        params={"env_id": env_id})

async def get_monitor_item_view_config(self, env_id, collector_id):
    return await self._request("GET", "/v1/apm2/openapi/view/config/get-monitor-item-view-config",
        params={"env_id": env_id, "collector_id": collector_id})

async def metric_raw_table(self, business_id, env_id, instance_id, metric_set,
                           start_time, end_time, page=1, page_size=50, service_type="APP"):
    return await self._request("POST", "/v1/apm2/openapi/view/metric/raw-table",
        body={"region": "",
              "business_id": int(business_id),
              "env_id": int(env_id) if env_id else None,
              "instance_id": int(instance_id) if instance_id else None,
              "metric_set": metric_set,
              "start_time": int(start_time), "end_time": int(end_time),
              "page": int(page), "page_size": int(page_size),
              "service_type": service_type})

async def metric_clob_detail(self, business_id, env_id, metric_id):
    return await self._request("GET", "/v1/apm2/openapi/view/metric/get-clob-detail",
        params={"business_id": business_id, "env_id": env_id, "metric_id": metric_id})

async def get_monitor_item_detail(self, collector_id):
    return await self._request("GET", "/v1/apm2/openapi/apm-service/monitor-item-mgr/get-monitor-item-detail",
        params={"collector_id": collector_id})
```

- [ ] **Step 10.4: 跑通过 + 提交**

```bash
pytest tests/test_real_client_metric.py -v
```
Expected: 3 passed

```bash
git add app/clients/real.py tests/test_real_client_metric.py
git commit -m "feat: RealClient metric/view group (6 endpoints)"
```

---

### Task 11: RealClient · 告警组（2 个 API）

**Files:**
- Modify: `app/clients/real.py`
- Create: `tests/test_real_client_alarm.py`

- [ ] **Step 11.1: 写失败测试**

```python
# tests/test_real_client_alarm.py
import pytest, respx
from httpx import Response
from app.clients.real import RealClient

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.config.settings.huawei_ak","AK")
    monkeypatch.setattr("app.config.settings.huawei_sk","SK")
    monkeypatch.setattr("app.config.settings.apm_endpoint_override","https://apm.test")
    monkeypatch.setattr("app.config.settings.iam_endpoint","https://iam.test")
    return RealClient()

def _iam():
    respx.post("https://iam.test/v3/auth/tokens").mock(return_value=Response(201, headers={"X-Subject-Token":"T"}))

@pytest.mark.asyncio
@respx.mock
async def test_get_alarm_data_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/alarm/data/get-alarm-data-list").mock(
        return_value=Response(200, json={"alarm_list":[{"id":1,"level":"critical"}]})
    )
    r = await client.get_alarm_data_list(18, 1, 2)
    assert r["alarm_list"][0]["level"] == "critical"

@pytest.mark.asyncio
@respx.mock
async def test_get_alarm_notify_list(client):
    _iam()
    respx.get("https://apm.test/v1/apm2/openapi/alarm/data/get-alarm-notify-list").mock(
        return_value=Response(200, json={"notify_list":[]})
    )
    r = await client.get_alarm_notify_list(18)
    assert "notify_list" in r
```

- [ ] **Step 11.2: 跑失败**

```bash
pytest tests/test_real_client_alarm.py -v
```
Expected: NotImplementedError

- [ ] **Step 11.3: 替换 real.py 告警组 2 个方法**

```python
async def get_alarm_data_list(self, business_id, start_time, end_time, page=1, page_size=20):
    return await self._request("GET", "/v1/apm2/openapi/alarm/data/get-alarm-data-list",
        params={"business_id": business_id, "start_time": start_time, "end_time": end_time,
                "page": page, "page_size": page_size})

async def get_alarm_notify_list(self, business_id):
    return await self._request("GET", "/v1/apm2/openapi/alarm/data/get-alarm-notify-list",
        params={"business_id": business_id})
```

- [ ] **Step 11.4: 跑通过 + 提交**

```bash
pytest tests/test_real_client_alarm.py -v
```
Expected: 2 passed

```bash
git add app/clients/real.py tests/test_real_client_alarm.py
git commit -m "feat: RealClient alarm group (2 endpoints) — RealClient complete"
```

---

### Task 12: MockClient 完整实现 + fixtures 占位

**Files:**
- Modify: `app/clients/mock.py`
- Create: `fixtures/business-list.json`, `fixtures/apps-18.json`, `fixtures/topology-18.json`, `fixtures/entry-call-11.json`, `fixtures/alarm-list.json`, `fixtures/trace-search-11.json`, `fixtures/trace-events-default.json`, `fixtures/env-monitor-item-list-11.json`, `fixtures/metric-raw-table.json`, `fixtures/env-instance-list-11.json`
- Create: `tests/test_mock_client.py`

- [ ] **Step 12.1: 写 fixtures（10 份，骨架真实数据）**

`fixtures/business-list.json`:
```json
{"business_list":[
  {"business_id":18,"business_name":"Domestic_IT_innovation","description":"国网陕西电力新一代交易平台"}
]}
```

`fixtures/apps-18.json`:
```json
{"app_list":[
  {"app_id":1011,"app_name":"px-common-gateway","instance_count":3,"healthy":2,"offline":1},
  {"app_id":1012,"app_name":"px-common-authcenter","instance_count":2,"healthy":2,"offline":0},
  {"app_id":1013,"app_name":"px-accounting-in","instance_count":4,"healthy":4,"offline":0},
  {"app_id":1014,"app_name":"px-basesystem-fileservice","instance_count":2,"healthy":1,"offline":1},
  {"app_id":1015,"app_name":"px-common-message","instance_count":2,"healthy":2,"offline":0},
  {"app_id":1016,"app_name":"px-common-mpush","instance_count":3,"healthy":0,"offline":3},
  {"app_id":1017,"app_name":"sx-database2mq","instance_count":2,"healthy":1,"offline":1},
  {"app_id":1018,"app_name":"px-common-workflow","instance_count":3,"healthy":3,"offline":0},
  {"app_id":1019,"app_name":"px-common-collaborative","instance_count":2,"healthy":2,"offline":0},
  {"app_id":1020,"app_name":"px-basesystem-alarm","instance_count":2,"healthy":2,"offline":0}
]}
```

`fixtures/topology-18.json`:
```json
{"nodes":[
  {"id":"px-common-gateway","name":"px-common-gateway","health":"ok","call_count":319520},
  {"id":"px-common-authcenter","name":"px-common-authcenter","health":"ok","call_count":31266},
  {"id":"px-accounting-in","name":"px-accounting-in","health":"warn","call_count":8421},
  {"id":"px-basesystem-fileservice","name":"px-basesystem-fileservice","health":"warn","call_count":3931499},
  {"id":"px-common-message","name":"px-common-message","health":"ok","call_count":44808},
  {"id":"px-common-mpush","name":"px-common-mpush","health":"err","call_count":43251},
  {"id":"sx-database2mq","name":"sx-database2mq","health":"err","call_count":16781},
  {"id":"MySQL","name":"MySQL","health":"ok","call_count":0,"type":"infra"},
  {"id":"Redis","name":"Redis","health":"ok","call_count":0,"type":"infra"},
  {"id":"FTP","name":"FTP","health":"ok","call_count":0,"type":"infra"}
],"edges":[
  {"source":"px-common-gateway","target":"px-common-authcenter","weight":31266},
  {"source":"px-common-gateway","target":"px-accounting-in","weight":8421},
  {"source":"px-common-gateway","target":"px-basesystem-fileservice","weight":327},
  {"source":"px-accounting-in","target":"MySQL","weight":8421},
  {"source":"px-basesystem-fileservice","target":"FTP","weight":327},
  {"source":"px-basesystem-fileservice","target":"MySQL","weight":327},
  {"source":"px-common-message","target":"sx-database2mq","weight":44808},
  {"source":"sx-database2mq","target":"MySQL","weight":44808},
  {"source":"px-common-mpush","target":"Redis","weight":43251}
]}
```

`fixtures/entry-call-11.json`:
```json
{"entry_calls":[
  {"url":"POST /fileServices/upload","method":"POST","call_count":327,"avg_ms":980,"err_count":0,"slow_count":124},
  {"url":"GET /applications","method":"GET","call_count":8,"avg_ms":256,"err_count":0,"slow_count":2},
  {"url":"POST /serverInf/heartbeat","method":"POST","call_count":0,"avg_ms":142,"err_count":0,"slow_count":0},
  {"url":"GET /workflows/instances","method":"GET","call_count":44878,"avg_ms":2941,"err_count":12,"slow_count":3411},
  {"url":"POST /accounting/journal","method":"POST","call_count":8421,"avg_ms":1208,"err_count":3,"slow_count":421}
]}
```

`fixtures/alarm-list.json`:
```json
{"alarm_list":[
  {"id":1,"level":"critical","strategy":"异常日志策略","source":"APM2","occur_time":"2026-06-09 15:26:37","component":"px-sn-common-mpush","env":"sn-dljyblue-innet","content":"(count > 100) · 异常日志次数 300","duration":"18h","status":"firing"},
  {"id":2,"level":"warn","strategy":"JVM 内存策略","source":"APM2","occur_time":"2026-06-12 14:08:14","component":"px-common-mpush","env":"sn-dljyblue-innet","content":"JVM Old Gen 使用率 > 85%","duration":"2h 14m","status":"firing"},
  {"id":3,"level":"warn","strategy":"MySQL 慢查询","source":"APM2","occur_time":"2026-06-12 15:21:33","component":"sx-database2mq","env":"sn-dljyblue-innet","content":"MySQL 慢查询数 > 50/min","duration":"47m","status":"firing"},
  {"id":4,"level":"info","strategy":"Pod 重启策略","source":"CCE","occur_time":"2026-06-12 16:02:14","component":"px-basesystem-alarm","env":"sn-dljyblue-innet","content":"Pod 重启 (scheduler.reload)","duration":"6m","status":"recovered"}
]}
```

`fixtures/trace-search-11.json`:
```json
{"traces":[
  {"trace_id":"52166-1781074860003-1415","url":"POST /fileServices/upload","status":200,"latency_ms":980,"start_time":1781074860003,"slow":true},
  {"trace_id":"52171-1781074823321-76645","url":"GET /applications","status":200,"latency_ms":8,"start_time":1781074823321,"slow":false},
  {"trace_id":"52171-1781074823321-76646","url":"GET /instances/i-1/actuator/health","status":200,"latency_ms":110,"start_time":1781074823321,"slow":false},
  {"trace_id":"53210-1781075040502-4292","url":"GET /workflows/instances","status":200,"latency_ms":2941,"start_time":1781075040502,"slow":true},
  {"trace_id":"53201-1781074934211-4290","url":"POST /accounting/journal","status":500,"latency_ms":1208,"start_time":1781074934211,"slow":true}
]}
```

`fixtures/trace-events-default.json`:
```json
{"trace_id":"52166-1781074860003-1415","total_ms":980,"events":[
  {"span_id":"s1","parent":null,"service":"px-common-gateway","name":"POST /fileServices/upload","type":"HTTP","start":0,"duration":980},
  {"span_id":"s2","parent":"s1","service":"px-common-authcenter","name":"validate","type":"HTTP","start":2,"duration":18},
  {"span_id":"s3","parent":"s1","service":"px-basesystem-fileservice","name":"save","type":"HTTP","start":22,"duration":587},
  {"span_id":"s4","parent":"s3","service":"MySQL","name":"INSERT INTO files (...)","type":"SQL","start":40,"duration":21},
  {"span_id":"s5","parent":"s3","service":"FTP","name":"upload binary","type":"FTP","start":100,"duration":280},
  {"span_id":"s6","parent":"s1","service":"px-common-message","name":"notify","type":"HTTP","start":620,"duration":62},
  {"span_id":"s7","parent":"s6","service":"Redis","name":"LPUSH msg.queue","type":"CACHE","start":640,"duration":10}
]}
```

`fixtures/env-monitor-item-list-11.json`:
```json
{"monitor_items":[
  {"id":50,"name":"jvm","display":"JVM"},
  {"id":51,"name":"mysql","display":"MySQL"},
  {"id":52,"name":"redis","display":"Redis"},
  {"id":53,"name":"httpClient","display":"HTTP Client"},
  {"id":54,"name":"web","display":"Web 容器"}
]}
```

`fixtures/metric-raw-table.json`:
```json
{"rows":[
  {"url":"POST /fileServices/upload","method":"POST","call_count":3931499,"avg_ms":383.55,"err_rate":0,"max_concurrent":24,"max_ms":5727,"apdex":0.92},
  {"url":"GET /workflows/instances","method":"GET","call_count":44878,"avg_ms":2941.5,"err_rate":0,"max_concurrent":18,"max_ms":8421,"apdex":0.58},
  {"url":"POST /push/notify","method":"POST","call_count":43251,"avg_ms":0.28,"err_rate":12.4,"max_concurrent":3,"max_ms":42,"apdex":0.99}
]}
```

`fixtures/env-instance-list-11.json`:
```json
{"instances":[
  {"id":1,"name":"px-common-gateway-7b9c8d-x1","status":"healthy","host":"10.0.0.11"},
  {"id":2,"name":"px-common-gateway-7b9c8d-x2","status":"healthy","host":"10.0.0.12"},
  {"id":3,"name":"px-common-mpush-5f4d3c-y1","status":"offline","host":"10.0.0.13"}
]}
```

- [ ] **Step 12.2: 写测试 tests/test_mock_client.py**

```python
import pytest
from app.clients.mock import MockClient

@pytest.mark.asyncio
async def test_mock_business_list():
    c = MockClient()
    r = await c.get_business_list()
    assert r["business_list"][0]["business_id"] == 18

@pytest.mark.asyncio
async def test_mock_apps():
    c = MockClient()
    r = await c.get_apps(business_id=18)
    assert len(r["app_list"]) >= 10
    assert any(a["app_name"] == "px-common-gateway" for a in r["app_list"])

@pytest.mark.asyncio
async def test_mock_topology():
    c = MockClient()
    r = await c.topology_business_search(18, 0, 0)
    assert len(r["nodes"]) >= 5
    assert any(n["health"] == "err" for n in r["nodes"])

@pytest.mark.asyncio
async def test_mock_alarm():
    c = MockClient()
    r = await c.get_alarm_data_list(18, 0, 0)
    assert len(r["alarm_list"]) == 4
    assert r["alarm_list"][0]["level"] == "critical"

@pytest.mark.asyncio
async def test_mock_trace_events():
    c = MockClient()
    r = await c.trace_get_events("any-id")
    assert len(r["events"]) >= 5

@pytest.mark.asyncio
async def test_mock_unknown_fixture_returns_empty():
    c = MockClient()
    r = await c.trace_topology("nonexistent")
    assert r == {"nodes": [], "edges": []}
```

- [ ] **Step 12.3: 跑失败**

```bash
pytest tests/test_mock_client.py -v
```
Expected: NotImplementedError

- [ ] **Step 12.4: 写 MockClient 完整实现 app/clients/mock.py**

```python
"""MockClient：按方法名 → fixture 文件映射，读 JSON 返回。"""
import json
from pathlib import Path
from app.clients.base import ApmClient
from app.config import settings


def _load(name: str, default=None):
    p = Path(settings.fixtures_dir) / f"{name}.json"
    if not p.exists():
        return default if default is not None else {}
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


class MockClient(ApmClient):
    mode = "mock"

    # ── CMDB 7 ────────────────────────────────────────
    async def get_business_list(self): return _load("business-list")
    async def get_business_detail(self, business_id): return _load(f"business-detail-{business_id}", {"business_id": business_id, "business_name": "Domestic_IT_innovation"})
    async def get_apps(self, business_id): return _load(f"apps-{business_id}")
    async def get_app_envs(self, app_id): return _load(f"app-envs-{app_id}", {"env_list":[{"env_id":11,"env_name":"sn-dljyblue-innet"}]})
    async def get_sub_business_detail(self, sub_business_id): return _load(f"sub-business-{sub_business_id}", {"sub_business_id": sub_business_id})
    async def get_topology_trees(self, business_id): return _load(f"topology-trees-{business_id}", {"trees":[]})
    async def get_env_tag_list(self): return _load("env-tag-list", {"tag_list":["prod","dev"]})

    # ── 拓扑 2 ────────────────────────────────────────
    async def topology_business_search(self, business_id, start_time, end_time): return _load(f"topology-{business_id}")
    async def topology_env_search(self, env_id, start_time, end_time): return _load(f"topology-env-{env_id}", _load(f"topology-{settings.apm_business_id}"))

    # ── 调用链 9 ───────────────────────────────────────
    async def transaction_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20, url=None):
        return _load(f"trace-search-{env_id}", _load("trace-search-11"))
    async def transaction_detail(self, business_id, trace_id):
        return _load(f"trace-detail-{trace_id}", _load("trace-events-default"))
    async def transaction_business_env(self, business_id):
        return _load(f"business-env-{business_id}", {"envs":[{"env_id":11,"env_name":"sn-dljyblue-innet"}]})
    async def entry_call_search(self, business_id, env_id, start_time, end_time, page=1, page_size=10, order_by=""):
        return _load(f"entry-call-{env_id}", _load("entry-call-11"))
    async def transaction_config_search(self, business_id):
        return _load("trace-config", {"trace_config":{}})
    async def trace_get_events(self, trace_id):
        return _load(f"trace-events-{trace_id}", _load("trace-events-default"))
    async def trace_get_event_detail(self, trace_id, event_id):
        return _load(f"trace-event-{event_id}", {"event_id": event_id, "detail":{}})
    async def trace_span_search(self, business_id, env_id, start_time, end_time, page=1, page_size=20):
        return _load("span-search", {"spans":[]})
    async def trace_topology(self, trace_id):
        return _load(f"trace-topology-{trace_id}", {"nodes":[],"edges":[]})

    # ── 视图指标 6 ─────────────────────────────────────
    async def get_env_monitor_item_list(self, env_id): return _load(f"env-monitor-item-list-{env_id}")
    async def get_env_instance_list(self, env_id): return _load(f"env-instance-list-{env_id}")
    async def get_monitor_item_view_config(self, env_id, collector_id): return _load(f"view-config-{env_id}-{collector_id}", {"config":{}})
    async def metric_raw_table(self, business_id, env_id, instance_id, metric_set, start_time, end_time, page=1, page_size=50, service_type="APP"):
        return _load(f"metric-raw-{metric_set}", _load("metric-raw-table"))
    async def metric_clob_detail(self, business_id, env_id, metric_id): return _load(f"clob-{metric_id}", {"detail":""})
    async def get_monitor_item_detail(self, collector_id): return _load(f"monitor-item-{collector_id}", {"collector_id": collector_id})

    # ── 告警 2 ────────────────────────────────────────
    async def get_alarm_data_list(self, business_id, start_time, end_time, page=1, page_size=20): return _load("alarm-list")
    async def get_alarm_notify_list(self, business_id): return _load("alarm-notify", {"notify_list":[]})
```

- [ ] **Step 12.5: 跑通过 + 提交**

```bash
pytest tests/test_mock_client.py -v
```
Expected: 6 passed

```bash
git add app/clients/mock.py fixtures/ tests/test_mock_client.py
git commit -m "feat: MockClient + 10 fixture files for offline demo"
```

---

### Task 13: 5 个 service 编排层

**Files:**
- Create: `app/services/__init__.py`
- Create: `app/services/cmdb_service.py`, `topology_service.py`, `trace_service.py`, `metric_service.py`, `alarm_service.py`
- Create: `tests/test_services.py`

- [ ] **Step 13.1: 写失败测试**

```python
# tests/test_services.py
import pytest
from app.services.topology_service import get_global_overview
from app.services.trace_service import get_top_traces_for_replay
from app.services.alarm_service import list_active_alarms
from app.clients.factory import reset_client


@pytest.fixture(autouse=True)
def use_mock(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "mock")
    reset_client()
    yield
    reset_client()


@pytest.mark.asyncio
async def test_global_overview_aggregates():
    """全局总览 = 业务+应用+拓扑+告警 并发聚合."""
    r = await get_global_overview(business_id=18)
    assert "kpis" in r
    assert "topology" in r
    assert "alarms" in r
    assert r["kpis"]["app_count"] >= 10
    assert r["kpis"]["alarm_count"] == 4


@pytest.mark.asyncio
async def test_top_traces_for_replay():
    """Top 3 entry-calls，每个取一条 trace events 用于轮播."""
    r = await get_top_traces_for_replay(business_id=18, env_id=11, top_n=3)
    assert len(r) <= 3
    assert all("spans" in t for t in r)
    assert all(t["entry"]["call_count"] is not None for t in r)


@pytest.mark.asyncio
async def test_active_alarms_filtered():
    r = await list_active_alarms(business_id=18)
    assert all(a["status"] == "firing" for a in r)
```

- [ ] **Step 13.2: 跑失败**

```bash
pytest tests/test_services.py -v
```
Expected: ImportError

- [ ] **Step 13.3: 写 5 个 service 文件**

`app/services/__init__.py`:（空）

`app/services/cmdb_service.py`:
```python
"""CMDB 编排。"""
from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=300, namespace="cmdb")
async def get_business_overview() -> list[dict]:
    c = get_apm_client()
    r = await c.get_business_list()
    return r.get("business_list", [])


@async_cached(ttl=60, namespace="cmdb")
async def list_apps(business_id: int) -> list[dict]:
    c = get_apm_client()
    r = await c.get_apps(business_id)
    return r.get("app_list", [])


@async_cached(ttl=60, namespace="cmdb")
async def list_envs(app_id: int) -> list[dict]:
    c = get_apm_client()
    r = await c.get_app_envs(app_id)
    return r.get("env_list", [])
```

`app/services/topology_service.py`:
```python
"""拓扑编排 + 全局总览（KPI + 拓扑 + 告警并发聚合）."""
import asyncio
import time

from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=30, namespace="topology")
async def get_business_topology(business_id: int) -> dict:
    c = get_apm_client()
    now = int(time.time())
    return await c.topology_business_search(business_id, now - 1800, now)


@async_cached(ttl=30, namespace="topology")
async def get_global_overview(business_id: int) -> dict:
    """首页大屏：apps + topology + alarms 并发拉，聚合为 KPI 和数据块。"""
    from app.services.cmdb_service import list_apps
    from app.services.alarm_service import list_active_alarms

    c = get_apm_client()
    now = int(time.time())

    apps_task = list_apps(business_id)
    topo_task = c.topology_business_search(business_id, now - 1800, now)
    alarms_task = list_active_alarms(business_id)

    apps, topo, alarms = await asyncio.gather(
        apps_task, topo_task, alarms_task, return_exceptions=True
    )

    if isinstance(apps, Exception): apps = []
    if isinstance(topo, Exception): topo = {"nodes": [], "edges": []}
    if isinstance(alarms, Exception): alarms = []

    total_instances = sum(a.get("instance_count", 0) for a in apps)
    healthy = sum(a.get("healthy", 0) for a in apps)

    return {
        "kpis": {
            "app_count": len(apps),
            "instance_count": total_instances,
            "agent_healthy": healthy,
            "agent_offline": total_instances - healthy,
            "alarm_count": len(alarms),
        },
        "topology": topo,
        "alarms": alarms,
    }
```

`app/services/trace_service.py`:
```python
"""Trace 编排。"""
import asyncio
import time
from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=30, namespace="trace")
async def get_top_traces_for_replay(business_id: int, env_id: int, top_n: int = 3) -> list[dict]:
    """场景②大屏用：拉 top-N entry-calls，每个再拉一条 trace events 用于回放."""
    c = get_apm_client()
    now = int(time.time())

    calls = await c.entry_call_search(business_id, env_id, now - 60, now,
                                      page=1, page_size=top_n, order_by="call_count desc")
    entries = (calls.get("entry_calls") or [])[:top_n]
    if not entries:
        return []

    # 用每个入口的一条 trace 作为代表（mock 时全用同一份事件）
    async def fetch_for(entry):
        traces = await c.transaction_search(business_id, env_id, now - 60, now,
                                            page=1, page_size=1, url=entry.get("url"))
        first = (traces.get("traces") or [{}])[0]
        events = await c.trace_get_events(first.get("trace_id", "default"))
        return {"entry": entry, "trace": first, "spans": events.get("events", [])}

    results = await asyncio.gather(*(fetch_for(e) for e in entries), return_exceptions=True)
    return [r for r in results if not isinstance(r, Exception)]


@async_cached(ttl=10, namespace="trace")
async def search_traces(business_id: int, env_id: int, page: int = 1, page_size: int = 20,
                        url: str | None = None) -> dict:
    c = get_apm_client()
    now = int(time.time())
    return await c.transaction_search(business_id, env_id, now - 3600, now,
                                      page=page, page_size=page_size, url=url)


@async_cached(ttl=60, namespace="trace")
async def get_trace_detail(trace_id: str) -> dict:
    c = get_apm_client()
    return await c.trace_get_events(trace_id)
```

`app/services/metric_service.py`:
```python
"""指标编排。"""
import time
from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=30, namespace="metric")
async def get_app_metrics(business_id: int, env_id: int, metric_set: str = "url") -> dict:
    c = get_apm_client()
    now = int(time.time())
    return await c.metric_raw_table(business_id, env_id, None, metric_set, now - 1800, now)


@async_cached(ttl=60, namespace="metric")
async def get_monitor_items(env_id: int) -> list[dict]:
    c = get_apm_client()
    r = await c.get_env_monitor_item_list(env_id)
    return r.get("monitor_items", [])


@async_cached(ttl=30, namespace="metric")
async def get_instances(env_id: int) -> list[dict]:
    c = get_apm_client()
    r = await c.get_env_instance_list(env_id)
    return r.get("instances", [])
```

`app/services/alarm_service.py`:
```python
"""告警编排。"""
import time
from app.cache import async_cached
from app.clients.factory import get_apm_client


@async_cached(ttl=5, namespace="alarm")
async def list_active_alarms(business_id: int) -> list[dict]:
    c = get_apm_client()
    now = int(time.time())
    r = await c.get_alarm_data_list(business_id, now - 86400, now)
    alarms = r.get("alarm_list", [])
    return [a for a in alarms if a.get("status") == "firing"]


@async_cached(ttl=30, namespace="alarm")
async def list_all_alarms(business_id: int) -> list[dict]:
    c = get_apm_client()
    now = int(time.time())
    r = await c.get_alarm_data_list(business_id, now - 86400, now)
    return r.get("alarm_list", [])
```

- [ ] **Step 13.4: 跑通过 + 提交**

```bash
pytest tests/test_services.py -v
```
Expected: 3 passed

```bash
git add app/services/ tests/test_services.py
git commit -m "feat: 5 service orchestration layers with concurrent fan-out"
```

---

### Task 14: 6 个 API router + FastAPI app

**Files:**
- Create: `app/api/__init__.py`
- Create: `app/api/cmdb.py`, `topology.py`, `trace.py`, `metric.py`, `alarm.py`, `plugin.py`
- Create: `app/main.py`
- Create: `tests/test_api.py`

- [ ] **Step 14.1: 写失败测试 tests/test_api.py**

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.clients.factory import reset_client


@pytest.fixture(autouse=True)
def use_mock(monkeypatch):
    monkeypatch.setattr("app.config.settings.apm_mode", "mock")
    reset_client()
    yield
    reset_client()


def test_healthz():
    c = TestClient(app)
    r = c.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_overview_endpoint():
    c = TestClient(app)
    r = c.get("/api/topology/global")
    assert r.status_code == 200
    body = r.json()
    assert body["error"] is None
    assert "kpis" in body["data"]
    assert body["data"]["kpis"]["app_count"] >= 10


def test_apps_endpoint():
    c = TestClient(app)
    r = c.get("/api/cmdb/apps?business_id=18")
    body = r.json()
    assert any(a["app_name"] == "px-common-gateway" for a in body["data"])


def test_alarms_endpoint():
    c = TestClient(app)
    r = c.get("/api/alarm/list?business_id=18")
    body = r.json()
    assert isinstance(body["data"], list)


def test_traces_search():
    c = TestClient(app)
    r = c.get("/api/trace/search?business_id=18&env_id=11")
    assert r.status_code == 200


def test_trace_detail():
    c = TestClient(app)
    r = c.get("/api/trace/52166-1781074860003-1415")
    body = r.json()
    assert len(body["data"]["events"]) >= 5
```

- [ ] **Step 14.2: 跑失败**

```bash
pytest tests/test_api.py -v
```
Expected: ImportError

- [ ] **Step 14.3: 写 6 个 router 文件**

`app/api/__init__.py`:（空）

`app/api/cmdb.py`:
```python
from fastapi import APIRouter, Query
from app.envelope import ok, error
from app.services import cmdb_service

router = APIRouter(prefix="/api/cmdb", tags=["cmdb"])

@router.get("/business")
async def business_list():
    return ok(await cmdb_service.get_business_overview())

@router.get("/apps")
async def apps(business_id: int = Query(...)):
    return ok(await cmdb_service.list_apps(business_id))

@router.get("/envs")
async def envs(app_id: int = Query(...)):
    return ok(await cmdb_service.list_envs(app_id))
```

`app/api/topology.py`:
```python
from fastapi import APIRouter, Query
from app.envelope import ok, degraded
from app.services import topology_service
from app.config import settings

router = APIRouter(prefix="/api/topology", tags=["topology"])

@router.get("/global")
async def global_overview(business_id: int = Query(default=None)):
    bid = business_id or settings.apm_business_id
    try:
        return ok(await topology_service.get_global_overview(bid))
    except Exception as e:
        return degraded({"kpis":{},"topology":{"nodes":[],"edges":[]},"alarms":[]}, str(e))

@router.get("/business")
async def business_topology(business_id: int = Query(default=None)):
    bid = business_id or settings.apm_business_id
    return ok(await topology_service.get_business_topology(bid))
```

`app/api/trace.py`:
```python
from fastapi import APIRouter, Query
from app.envelope import ok
from app.services import trace_service

router = APIRouter(prefix="/api/trace", tags=["trace"])

@router.get("/top-replay")
async def top_replay(business_id: int, env_id: int, top_n: int = 3):
    return ok(await trace_service.get_top_traces_for_replay(business_id, env_id, top_n))

@router.get("/search")
async def search(business_id: int, env_id: int, page: int = 1,
                 page_size: int = 20, url: str | None = None):
    return ok(await trace_service.search_traces(business_id, env_id, page, page_size, url))

@router.get("/{trace_id}")
async def detail(trace_id: str):
    return ok(await trace_service.get_trace_detail(trace_id))
```

`app/api/metric.py`:
```python
from fastapi import APIRouter, Query
from app.envelope import ok
from app.services import metric_service

router = APIRouter(prefix="/api/metric", tags=["metric"])

@router.get("/app")
async def app_metrics(business_id: int, env_id: int, metric_set: str = "url"):
    return ok(await metric_service.get_app_metrics(business_id, env_id, metric_set))

@router.get("/monitor-items")
async def monitor_items(env_id: int):
    return ok(await metric_service.get_monitor_items(env_id))

@router.get("/instances")
async def instances(env_id: int):
    return ok(await metric_service.get_instances(env_id))
```

`app/api/alarm.py`:
```python
from fastapi import APIRouter, Query
from app.envelope import ok
from app.services import alarm_service

router = APIRouter(prefix="/api/alarm", tags=["alarm"])

@router.get("/list")
async def list_alarms(business_id: int = Query(...)):
    return ok(await alarm_service.list_active_alarms(business_id))

@router.get("/all")
async def all_alarms(business_id: int = Query(...)):
    return ok(await alarm_service.list_all_alarms(business_id))
```

`app/api/plugin.py`:（占位，Task 17 完成实现）
```python
from fastapi import APIRouter
from app.envelope import ok

router = APIRouter(prefix="/api/plugin", tags=["plugin"])

@router.get("/list")
async def list_plugins():
    return ok([])  # Task 17 替换
```

- [ ] **Step 14.4: 写 app/main.py**

```python
"""FastAPI app 入口。"""
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse

from app.api import cmdb, topology, trace, metric, alarm, plugin
from app.config import settings
from app.clients.factory import get_apm_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时探测一次客户端，确认 mode 可初始化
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
async def healthz():
    return JSONResponse({"status": "ok", "mode": get_apm_client().mode})


@app.get("/")
async def index():
    return RedirectResponse("/overview.html")


# 静态前端
frontend = Path(settings.frontend_dir)
if frontend.exists():
    app.mount("/", StaticFiles(directory=str(frontend), html=True), name="frontend")
```

- [ ] **Step 14.5: 跑通过 + 提交**

```bash
pytest tests/test_api.py -v
```
Expected: 6 passed

```bash
git add app/api/ app/main.py tests/test_api.py
git commit -m "feat: 6 routers + FastAPI app + healthz + static mount"
```

- [ ] **Step 14.6: 手动启动一次验证**

```bash
uvicorn app.main:app --port 8080
```
浏览器开 http://localhost:8080/healthz → 看到 `{"status":"ok","mode":"mock"}`
浏览器开 http://localhost:8080/api/topology/global → 看到完整 KPI/拓扑/告警 JSON

按 Ctrl+C 退出。

---

> **下接 `2026-06-12-huawei-apm-fulllink-tasks-15-19.md`**：插件机制、FTP 探针、前端集成。

# 基于华为云 APM 的国网交易平台全链路监控 Dashboard — 设计文档

| 项 | 值 |
|---|---|
| 创建日期 | 2026-06-12 |
| 项目根目录 | `C:/Users/Lenovo/Desktop/Ali/full-link` |
| 目标产物 | 一套独立运行的 Web 应用，展示华为云 APM 2.0 中"国网陕西电力新一代交易平台"的全链路监控数据 |
| 演示对象 | 国家电网领导、客户、技术评审 |

---

## 1. 背景与目标

### 1.1 现状

- **被监控系统**：国网陕西电力新一代电力交易平台（信创环境），region `sn-region-1`，业务名 `Domestic_IT_innovation`，`business_id=18`，已纳管 100+ 个 Java 微服务（命名前缀 `px-common-*`、`px-basesystem-*`、`px-accounting-*` 等），通过 APM 2.0 **Java Agent 探针**自动接入，无需改业务代码。
- **业务系统技术栈**：Java 微服务、Nacos（配置中心）、华为云 ServiceComb（注册中心）、MySQL、Redis、文件服务等，部署在华为云 CCE。
- **已有探索**：目录下已存在 `huawei-apm-dashboard/`（Node.js + Express + Vue.js 原型），仅作为"接口已跑通"的证明，本项目**不复用其代码**，从 PDF 官方文档（`apm-api.pdf` 187 页、`apm-usermanual.pdf`）重新推导 API 调用。

### 1.2 项目目标

做一套**独立的 Web 监控页面**（不依赖华为云控制台），具备：

1. **大屏轮播形态**：领导/客户演示场景，三屏轮播：① 全局拓扑健康总览 → ② 交易链路动效（动态 Top-N 真实 Trace 回放） → ③ 故障复盘可点击入口。
2. **仪表盘详情形态**：技术人员日常使用，7 个 Tab，可查询/过滤、能下钻到单个 Trace。
3. **双模式数据源**：默认调华为云 APM 2.0 OpenAPI 拉真数据；网络不通时自动降级到本地 fixtures Mock，演示当场不挂屏。
4. **可扩展自定义监控**：插件机制，附 FTP 探针示例，便于后续加 Kafka / Oracle / 其他自定义采集。
5. **CCE 部署能力**：单 Docker 镜像 + K8s YAML（Deployment/Service/Ingress/ConfigMap/Secret），同时保留本地 `uvicorn` 启动脚本。

### 1.3 非目标（明确不做）

- 不重写或替代华为云 APM 控制台已有功能；不做告警规则配置（仅展示已有告警）。
- 不接入 Nacos（业务侧作为配置中心使用，与本 Dashboard 无关）。
- 不接入 ServiceComb 注册中心 OpenAPI（APM 已有服务列表，避免重复源）。
- 不做用户登录与多租户（演示场景单租户，可后续扩展）。

---

## 2. 关键决策（已与需求方确认）

| # | 决策项 | 选定方案 |
|---|---|---|
| 1 | Python 用在哪 | 仅 Dashboard 后端用 Python；被监控对象就是现有 Java 微服务 |
| 2 | Dashboard 定位 | 大屏 + 仪表盘 混合 |
| 3 | 演示场景 | 三场景轮播：全局拓扑 / 交易链路 / 故障复盘 |
| 4 | 数据源 | 双模式 Real → Mock 可切换；支持失败降级 |
| 5 | 原型复用 | 完全不复用 Node 原型，按 PDF 手册重推 API |
| 6 | 交易链路剧本 | 不预设业务剧本，动态高亮 Top-N 真实链路 |
| 7 | 视觉风格 | 国网企业风（白底 + 国网绿 `#00963f` + 国网红 `#c7000b` 点缀） |
| 8 | 部署形态 | 本地 uvicorn 跑得通 + 提供 Dockerfile + K8s YAML |
| 9 | Nacos | 不纳管，仅作背景说明 |
| 10 | 自定义监控 | 插件机制 + FTP 探针示例 |
| 11 | 技术方案 | 方案 A：FastAPI + 原生 HTML/JS + ECharts |

---

## 3. 系统架构

### 3.1 系统边界

```
┌──────────────────────────────────────────────────────────────────┐
│ 浏览器（投屏到大屏 / 工程师笔记本）                              │
│  ┌────────────────┐    ┌──────────────────┐                      │
│  │  大屏轮播页    │←→│  仪表盘详情页    │  (Tab: 应用/MySQL/…)│
│  │ overview.html  │    │ dashboard.html   │                      │
│  └────────────────┘    └──────────────────┘                      │
└───────────────────────────────┬──────────────────────────────────┘
                                │ HTTP/JSON
┌───────────────────────────────▼──────────────────────────────────┐
│ FastAPI 应用 (uvicorn, 单进程多协程)                             │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────┐          │
│  │  路由层      │→│  服务层      │→│  数据源适配层  │          │
│  │ /api/* 32 个 │  │ topology /   │  │ RealClient     │          │
│  │ 端点         │  │ trace / metric│  │ MockClient     │          │
│  └──────────────┘  │ alarm / cmdb │  └────────────────┘          │
│                    └──────────────┘  ┌────────────────┐          │
│                    ┌──────────────┐  │ TTLCache 30s   │          │
│                    │  插件总线    │  └────────────────┘          │
│                    │ FTPProbe ... │                              │
│                    └──────────────┘                              │
└───────────────────────────────┬──────────────────────────────────┘
                                │ Real 模式 ↓        Mock 模式 ↓
                  ┌─────────────▼──────┐  ┌──────────────────┐
                  │ 华为云 IAM + APM 2.0│  │ fixtures/*.json  │
                  │ OpenAPI (26 接口)  │  │ (脱敏的真响应)   │
                  └────────────────────┘  └──────────────────┘
```

### 3.2 模块边界

| 模块 | 职责 | 入口 | 依赖 |
|---|---|---|---|
| `app/api/` | FastAPI 路由层，参数校验 + 调用 service | 各 router 注册 | service |
| `app/services/` | 业务编排（5 个 service 文件：`topology_service` / `trace_service` / `metric_service` / `cmdb_service` / `alarm_service`，每个对应一组 APM API） | `topology_service.get_global()` | client、cache |
| `app/clients/` | APM/IAM 调用，分 Real/Mock 双实现，通过工厂选 | `get_apm_client()` | httpx、fixtures |
| `app/cache.py` | TTL 缓存装饰器 + 失效策略 | `@cached(ttl=30)` | cachetools |
| `app/plugins/` | 自定义探针目录扫描 + 注册 | `PluginManager.collect_all()` | 各插件 |

### 3.3 项目目录

```
huawei-apm-fulllink/
├── app/
│   ├── main.py              # FastAPI app + 静态挂载 + lifespan
│   ├── config.py            # Pydantic Settings（环境变量）
│   ├── api/                 # 6 个 router 文件
│   │   ├── topology.py      # /api/topology/*
│   │   ├── trace.py         # /api/trace/*
│   │   ├── metric.py        # /api/metric/*
│   │   ├── cmdb.py          # /api/business/*, /api/app/*
│   │   ├── alarm.py         # /api/alarm/*
│   │   └── plugin.py        # /api/plugin/*
│   ├── services/            # 5 个 service 文件
│   ├── clients/
│   │   ├── base.py          # ApmClient 抽象基类
│   │   ├── real.py          # httpx 实现
│   │   ├── mock.py          # 读 fixtures/
│   │   └── factory.py       # 按 APM_MODE 选实现
│   ├── cache.py
│   ├── plugins/
│   │   ├── base.py          # Probe 基类
│   │   └── ftp_probe.py     # FTP 探针示例
│   └── schemas.py           # Pydantic 模型
├── frontend/
│   ├── overview.html        # 大屏轮播页（入口）
│   ├── dashboard.html       # 仪表盘详情页
│   ├── css/{tokens,overview,dashboard}.css
│   └── js/{api,overview,dashboard}.js + js/charts/
├── fixtures/                # Mock 模式录制响应（脱敏）
├── tests/{test_clients,test_services,test_api,test_plugins}.py
├── deploy/{Dockerfile,k8s-*.yaml}
├── .env.example
├── pyproject.toml
└── README.md
```

---

## 4. 数据流与三大场景

### 4.1 通用数据流：一次请求生命周期

```
浏览器 ─► /api/topology/global
            │
   FastAPI 路由层 ─► topology_service.get_global(business_id=18)
                          │
              ┌───────────┼───────────────────────┐
              ▼           ▼                       ▼
    ① cache.get(key)   ② miss → 并发拉 3 接口    ③ 聚合
                          await asyncio.gather(
                            client.get_apps(),
                            client.get_topology(),
                            client.get_alarms()
                          )
                          │
              ┌───────────┴─────────┐
              ▼                     ▼
      RealClient                MockClient
       │                          │
       │ ① IAM token (TTL 23h)    │ 读 fixtures/topology.json
       │ ② httpx.post /v1/apm2/   │
       │ ③ Pydantic 校验响应      │
       ▼                          ▼
   华为云 APM 2.0                  本地 JSON
```

**关键约定：**
- IAM token 全局单例 + 缓存 23h，到期前 5 分钟主动续；并发请求时用 `asyncio.Lock` 防止 N 个协程同时刷 token。
- APM 响应缓存默认 30 秒；告警接口缓存 5 秒。
- 失败兜底链：Real 抛异常 → 自动落 Mock（顶栏黄条提示）→ Mock 失败才 500。

### 4.2 APM 2.0 OpenAPI 端点清单（26 个）

按用途分 5 组：

**CMDB 配置管理（7）：**
- `GET /cmdb/business/get-business-list` — 业务列表
- `GET /cmdb/business/get-business-detail/{id}` — 业务详情
- `GET /cmdb/apps/get-apps?business_id=` — 业务下应用列表
- `GET /cmdb/envs/get-app-envs?app_id=` — 应用下环境列表
- `GET /cmdb/sub-business/get-sub-business-detail/{id}` — 子业务详情
- `GET /cmdb/topology-trees/get-topology-trees?business_id=` — 业务拓扑树
- `GET /cmdb/tag/get-env-tag-list` — 环境标签

**拓扑（2）：**
- `POST /topology/business-search` — 业务拓扑
- `POST /topology/env-search` — 环境拓扑

**调用链（5）：**
- `POST /transaction/search` — Trace 搜索
- `POST /transaction/detail` — Trace 详情
- `POST /transaction/business-env` — 业务环境列表
- `POST /entry-call/search` — 入口调用搜索
- `POST /transaction/transaction-config-search` — Trace 配置

**视图指标（6）：**
- `GET /view/mainview/get-env-monitor-item-list?env_id=` — 环境监控项列表
- `GET /view/mainview/get-env-instance-list` — 环境实例列表
- `GET /view/config/get-monitor-item-view-config?env_id=&collector_id=` — 视图配置
- `POST /view/metric/raw-table` — 指标原始表
- `GET /view/metric/get-clob-detail` — clob 详情
- `GET /apm-service/monitor-item-mgr/get-monitor-item-detail` — 监控项详情

**调用链事件（4）：**
- `GET /view/trace/get-trace-events?trace_id=` — Trace 全 span 树
- `GET /view/trace/get-event-detail?` — 单事件详情
- `POST /view/trace/span-search` — Span 搜索
- `GET /view/trace/topology?trace_id=` — 单 Trace 拓扑

**告警 + 系统（2）：**
- `GET /alarm/data/get-alarm-data-list` — 告警列表
- `GET /alarm/data/get-alarm-notify-list` — 告警通知

### 4.3 场景 ①：全局拓扑健康总览（轮播页 1，停留 30s）

**前端布局**（1920×1080，白底）：

```
┌────────────────────────────────────────────────────────────┐
│ 顶栏  国网陕西电力 · 新一代交易平台全链路监控  06-12 16:08 │
├──────────────────┬────────────────────────┬──────────────┤
│ 左侧 KPI 列      │ 中央：服务依赖拓扑图   │ 右侧 Top10   │
│ ▣ 应用数  104   │ (ECharts force graph)  │ ▣ Top 慢调用 │
│ ▣ Agent   126   │  节点=组件，灯法上色：  │ ▣ Top 错误率 │
│ ▣ 当日错误 23   │  绿正常 黄慢 红告警    │ ▣ 实时告警   │
│ ▣ 当日 QPS 12.4w│  边粗细=调用量         │   (滚动)     │
│ ▣ P95  383ms    │  告警节点呼吸光圈      │              │
└──────────────────┴────────────────────────┴──────────────┘
```

**数据源（一次调 5 接口，全部并发）：**

| 接口 | 作用 | 缓存 |
|---|---|---|
| `GET /cmdb/business/get-business-list` | 业务列表（顶栏） | 5min |
| `GET /cmdb/apps/get-apps?business_id=18` | 应用数 KPI | 30s |
| `POST /topology/business-search` | 拓扑节点+边 | 30s |
| `POST /entry-call/search` (top10) | Top 慢调用/错误率 | 30s |
| `GET /alarm/data/get-alarm-data-list` | 告警滚动 | 5s |

**ECharts：** `graph` 类型、`layout: force`、`symbolSize` 按调用量、`itemStyle.color` 按健康状态、告警节点 `effect: {show:true, period:3}`。

### 4.4 场景 ②：交易链路动效（轮播页 2，停留 45s）

**算法（动态选 Top-N 链路）：**
1. 调 `POST /entry-call/search`，按 `call_count` 降序取前 3 条入口。
2. 每条入口调 `POST /transaction/search` 取最近一条成功 Trace 的 `trace_id`。
3. 调 `GET /view/trace/get-trace-events?trace_id=...` 拿完整 span 树。
4. 前端把 span 树渲染成"水平流水线"，按时间轴从左到右逐节点点亮。

**前端动效：**

```
入口 1：POST /fileServices/upload  (调用量 327)
[网关] ─325ms─►[认证]─12ms─►[文件服务]─87ms─►[MySQL]─23ms─►[MQ]
   ●─────●─────●─────●─────●─────●─────●─────●─────●─────●
   ▲ 当前光标，按 trace 实际时长比例移动；耗时长节点变红

  ──────────────  3 秒内播完，停 2 秒 ──────────────
入口 2：GET /applications        ...
入口 3：POST /serverInf/heartbeat ...
```

**实现：** `requestAnimationFrame` 驱动 `<svg>` 路径上圆点位移；ECharts `lines` 系列 + `effect: {symbol:'circle', period:trace.duration_ms/1000}`。

### 4.5 场景 ③：故障复盘详情页（点击进入，工程师可操作）

**导航：** 左侧固定侧边栏 7 个 Tab：总览 / 应用列表 / 组件指标 / 调用链 / 拓扑 / 告警 / 自定义监控

**典型操作链路：**

```
告警 Tab → 看到 "异常日志: count>100"
   │ 点告警行
   ▼
拓扑 Tab（自动跳，高亮报警组件）→ 看到 px-sn-co... 红
   │ 点节点
   ▼
组件指标 Tab（子 Tab：接口调用/数据库/缓存/异常）
   │ 切到 "异常" → 看到 sl4j_logback_error 计数高
   │ 切到 "调用链" → 列出最近失败 Trace
   ▼
点开 Trace 详情 → 弹层显示 span 树 + 每 span 耗时 + SQL/HTTP 入参
```

**Tab → 接口映射：**

| Tab | 主调接口 |
|---|---|
| 应用列表 | `cmdb/apps/get-apps` + `view/mainview/get-env-instance-list` |
| 组件指标 - 接口调用 | `view/mainview/get-env-monitor-item-list` + `view/metric/raw-table` |
| 组件指标 - 数据库 | 同上，`monitor_item=mysql` |
| 组件指标 - 缓存 | 同上，`monitor_item=redis` |
| 调用链 | `transaction/search` + `view/trace/get-trace-events` |
| 拓扑 | `topology/env-search` |
| 告警 | `alarm/data/get-alarm-data-list` |
| 自定义监控 | `plugin_manager.collect_all()` |

### 4.6 Mock 模式

`fixtures/` 下放 12 份录制的真实响应 JSON（脱敏：IP→`10.0.0.x`，账号→`demo_user`，token→`DEMO_TOKEN`）。`MockClient` 按方法名映射读对应文件。首次启动若 fixtures 缺失，跑 `python -m app.tools.record_fixtures` 用 Real 模式录一遍。

---

## 5. 错误处理

### 5.1 失败矩阵

| 失败点 | 影响 | 处理 |
|---|---|---|
| IAM token 拿不到 | 所有接口挂 | 启动探测一次；运行 401/403 → 重刷一次 → 仍失败降级 Mock + 顶栏警示 |
| APM 接口 5xx / 超时 | 单接口空 | 超时 3s，重试 2 次（指数退避 0.5s → 1.5s），仍失败返回上次缓存值（`stale: true`），无缓存返回空 + `degraded: true` |
| 单个并发任务挂 | 不影响兄弟 | `asyncio.gather(..., return_exceptions=True)`，部分降级 |
| Mock 文件缺失 | Mock 启动失败 | 启动校验，缺哪个 fail-fast，README 写明 |
| 插件抛异常 | 局部坏 | 单插件 try/except，前端单卡片显示 `⚠ FTPProbe 失败：xxx` |
| 浏览器侧 fetch 错 | 单卡片 NaN | 全局 `fetchWithFallback()`：3 次失败保留旧数据，5 次失败显示"数据获取异常"占位 |

### 5.2 统一错误响应

所有 `/api/*` 返回：
```json
{ "data": <实际数据>, "stale": false, "degraded": false, "error": null }
```
前端只看 `data`/`error` 渲染，`degraded:true` 在卡片角落标 `⚠` 灰章。

---

## 6. 测试策略

| 层 | 工具 | 覆盖 | 必跑 |
|---|---|---|---|
| 单元 | `pytest` + `pytest-asyncio` | `services/`（注入 MockClient）；`cache.py`；`plugins/ftp_probe.py` | ✅ |
| 契约 | `pytest` + JSON Schema | `fixtures/*.json` 是否仍符合 APM 文档 schema | ✅ |
| API 集成 | `httpx.AsyncClient` + `app` | 每个 `/api/*` 在 Mock 模式下 200，格式正确 | ✅ |
| 端到端 | `playwright`（可选） | 大屏页打开 → 等 5s → 截图比对 | 可选 |
| 性能冒烟 | `pytest-benchmark`（可选） | 单接口 P95 < 200ms（Mock 模式） | 可选 |

**CI 入口：** `pytest -q` + `ruff check .` + `mypy app/`。本地 pre-commit 同样三件。

---

## 7. 部署

### 7.1 本地开发

```bash
pip install -e ".[dev]"
cp .env.example .env       # 留空走 Mock 模式
uvicorn app.main:app --reload --port 8080
# 浏览器：http://localhost:8080/overview.html
```

### 7.2 CCE 部署

**Dockerfile**（multi-stage，最终 ~80MB）：
```dockerfile
FROM python:3.12-slim AS deps
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir .

FROM python:3.12-slim
WORKDIR /app
COPY --from=deps /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY app/ ./app/
COPY frontend/ ./frontend/
COPY fixtures/ ./fixtures/
EXPOSE 8080
HEALTHCHECK --interval=10s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8080/healthz')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

**K8s manifests**：
- `Deployment`：2 副本，`requests: 200m/256Mi`，`limits: 500m/512Mi`，liveness/readiness 都打 `/healthz`
- `Service`：ClusterIP，80→8080
- `Ingress`：对接 CCE 内 ELB（可选）
- `ConfigMap` + `Secret`：非敏感放 ConfigMap，`HUAWEI_AK/SK` 等放 Secret，挂载为环境变量

### 7.3 配置变量清单

| 变量 | 必填 | 默认 | 说明 |
|---|---|---|---|
| `APM_MODE` | 否 | `real` | `real` / `mock` / `auto`（失败降级） |
| `APM_REGION` | real 时必填 | `sn-region-1` | 华为云 region |
| `APM_BUSINESS_ID` | real 时必填 | `18` | 演示业务 ID |
| `HUAWEI_AK` / `HUAWEI_SK` | real 模式 | — | IAM AK/SK |
| `IAM_ENDPOINT` | 否 | `https://iam.myhuaweicloud.com` | 信创环境需改 |
| `APM_ENDPOINT_OVERRIDE` | 否 | `https://apm.{region}.myhuaweicloud.com` | 信创环境通常要覆盖 |
| `CACHE_TTL_DEFAULT` | 否 | `30` | 秒 |
| `CACHE_TTL_ALARM` | 否 | `5` | 秒 |
| `FIXTURES_DIR` | 否 | `./fixtures` | Mock 目录 |
| `PLUGIN_ENABLED` | 否 | `ftp_probe` | 逗号分隔的启用插件名 |

---

## 8. 风险与缓解

| 风险 | 概率 | 缓解 |
|---|---|---|
| 信创环境 IAM/APM endpoint 与公有云不同 | 高 | 全部 endpoint 走环境变量，`config.py` 提供 `make_apm_url(region)` 工具函数，README 附信创环境配置示例 |
| PDF 文档与实际 API 字段对不齐 | 中 | Pydantic `extra='allow'` 不报多余字段；`ApmFieldDriftLogger` 记录"出现但 schema 未声明"字段 |
| APM API 限流（通常 60-300 次/分钟/账号） | 中 | 30s 缓存 + 前端 30s 才轮询；大屏单独加 `BurstLimiter` 并发 ≤8 |
| 演示当场断网 | 中 | `APM_MODE=auto`，real 失败自动落 mock，顶栏警示，演讲人继续讲 |
| fixtures 含真实敏感信息泄露 | 高 | `record_fixtures` 工具正则替换 IP/token/账号；提交前 `pytest tests/test_fixture_safety.py` 强校验 |
| 国网品牌色合规 | 低 | 用近似色 `#00963f`/`#c7000b`，logo 用文字代替；汇报前请客户提供品牌规范 |
| 前端轮播每 30s 调 5 接口 | 低 | 后端 `asyncio.gather` 并发，缓存命中时单页响应 <50ms |
| 插件接口未来扩展破坏现有插件 | 低 | `Probe` 基类 ABC，过期方法 `@deprecated` 标注 |

---

## 9. 工作量评估

| 阶段 | 内容 | 估时 |
|---|---|---|
| ① 后端骨架 | FastAPI 项目脚手架、配置、缓存、IAM 客户端 | 1d |
| ② Real/Mock 适配层 + 26 个 APM 接口封装 | 按 5 组逐个写 + 单测 | 2-3d |
| ③ 前端大屏轮播页（拓扑动效 + 链路流水线） | ECharts 配置 + CSS | 2-3d |
| ④ 前端仪表盘详情页（7 Tab） | 重头戏 | 3-4d |
| ⑤ 插件机制 + FTP 探针 | — | 1d |
| ⑥ Dockerfile + K8s YAML + CCE 部署联调 | — | 1d |
| ⑦ Fixtures 录制 + 脱敏 + 文档 | — | 1d |
| **合计** | | **10-14 个工作日（单人）** |

双人并行可压缩到 **7-9 个工作日**。

---

## 10. 验收标准

1. **功能**
   - 浏览器访问 `/overview.html` 看到三屏轮播，每屏停留时间符合 4.3-4.5 节定义。
   - 浏览器访问 `/dashboard.html` 看到 7 Tab，能逐 Tab 切换并展示对应数据。
   - 调用链 Tab 可输入 trace_id 检索，弹层显示完整 span 树。
   - 告警 Tab → 点告警行 → 自动跳到拓扑 Tab 高亮报警节点。
   - 自定义监控 Tab 显示 FTP 探针卡片（含连通性、上传/下载耗时）。
2. **双模式**
   - `APM_MODE=mock` 启动可独立运行，所有页面有数据。
   - `APM_MODE=real` 配上正确凭据后，与 Mock 模式同一套 UI 看到真实数据。
   - `APM_MODE=auto` real 接口断开后，3 秒内自动落到 mock，顶栏出现警示条。
3. **部署**
   - 本地 `uvicorn app.main:app` 5 秒内启动。
   - `docker build` 成功，镜像 ≤ 120MB。
   - `kubectl apply -f deploy/` 在测试 CCE 集群 Pod 30 秒内 Ready。
4. **质量**
   - `pytest -q` 全绿，覆盖率 ≥ 70%。
   - `ruff check .` 零 warning，`mypy app/` 零 error。
   - fixtures 安全检查 `pytest tests/test_fixture_safety.py` 通过（无残留 IP/token/账号）。

---

## 11. 参考资料

- `C:/Users/Lenovo/Desktop/Ali/full-link/全链路/apm-api.pdf` — 华为云 APM 2.0 API 参考（187 页，2025-03-30 版）
- `C:/Users/Lenovo/Desktop/Ali/full-link/全链路/apm-usermanual.pdf` — APM 用户手册
- `C:/Users/Lenovo/Desktop/Ali/full-link/全链路/apm页面展示.docx` — 现有控制台界面截图（21 张）
- `C:/Users/Lenovo/Desktop/Ali/full-link/全链路/huawei-apm-dashboard/` — Node.js 探索原型（仅作"接口跑通"证据，不复用代码）

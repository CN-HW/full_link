# 华为云 APM 全链路监控 Dashboard 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建一套独立 Python + 原生 HTML Web 应用，从华为云 APM 2.0 OpenAPI 拉国网陕西电力新一代交易平台的全链路监控数据，并支持 Real/Mock 双模式、CCE 部署、插件机制。

**Architecture:** FastAPI 异步后端通过 httpx 调华为云 IAM/APM OpenAPI（共 26 个端点），用 TTLCache 缓存响应。`ApmClient` 抽象基类 + `RealClient`/`MockClient` 双实现，按 `APM_MODE` 环境变量切换；失败时自动降级。前端用原生 HTML + Vanilla JS + ECharts，FastAPI 用 `StaticFiles` 同进程托管。插件机制扫描 `plugins/` 目录，FTP/Nacos/SSL 三个示例探针。Docker 单镜像 + K8s YAML 部署到 CCE。

**Tech Stack:** Python 3.12 · FastAPI 0.115 · httpx 0.27 · Pydantic 2.x · cachetools 5 · pytest 8 · pytest-asyncio · ruff · mypy · ECharts 5.4 · Docker · K8s

**Spec:** `docs/superpowers/specs/2026-06-12-huawei-apm-fulllink-design.md`

**Prototype:** `prototype/{overview.html,dashboard.html,tokens.css}` — 已完成的前端视觉设计稿，Task 19 会移入 `frontend/` 并对接 `/api/*`

---

## File Structure（实施前先想清楚每个文件干什么）

```
huawei-apm-fulllink/
├── pyproject.toml                项目元数据 + 依赖 + 工具配置
├── .env.example                  配置变量模板
├── .gitignore
├── README.md                     使用文档
│
├── app/
│   ├── __init__.py
│   ├── main.py                   FastAPI app + lifespan + 静态挂载 + /healthz
│   ├── config.py                 Pydantic Settings（环境变量）
│   ├── envelope.py               统一响应壳 ApiEnvelope
│   ├── cache.py                  TTLCache 装饰器
│   │
│   ├── clients/
│   │   ├── __init__.py
│   │   ├── base.py               ApmClient 抽象基类（26 个 abstract 方法）
│   │   ├── iam.py                IAM token 获取 + 缓存 + asyncio.Lock
│   │   ├── real.py               RealClient：httpx 实现
│   │   ├── mock.py               MockClient：读 fixtures/
│   │   └── factory.py            按 APM_MODE 选实现
│   │
│   ├── services/                 业务编排层
│   │   ├── __init__.py
│   │   ├── cmdb_service.py
│   │   ├── topology_service.py
│   │   ├── trace_service.py
│   │   ├── metric_service.py
│   │   └── alarm_service.py
│   │
│   ├── api/                      FastAPI 路由层
│   │   ├── __init__.py
│   │   ├── cmdb.py
│   │   ├── topology.py
│   │   ├── trace.py
│   │   ├── metric.py
│   │   ├── alarm.py
│   │   └── plugin.py
│   │
│   ├── plugins/
│   │   ├── __init__.py
│   │   ├── base.py               Probe ABC + PluginManager
│   │   ├── ftp_probe.py
│   │   ├── nacos_probe.py
│   │   └── ssl_probe.py
│   │
│   ├── schemas.py                Pydantic models（APM 响应结构）
│   └── tools/
│       └── record_fixtures.py    用 RealClient 录制并脱敏 fixtures
│
├── frontend/                     从 prototype/ 移入；改为 fetch /api/*
│   ├── overview.html
│   ├── dashboard.html
│   ├── tokens.css
│   ├── css/{overview,dashboard}.css   （从 HTML <style> 抽出）
│   └── js/
│       ├── api.js                fetch 封装 + degraded/stale 处理
│       ├── overview.js
│       └── dashboard.js
│
├── fixtures/                     Mock 数据（脱敏后的真响应）
│   ├── business-list.json
│   ├── apps-{business_id}.json
│   ├── topology-{business_id}.json
│   ├── entry-call-{env_id}.json
│   ├── alarm-list.json
│   ├── trace-search-{env_id}.json
│   ├── trace-events-{trace_id}.json
│   ├── env-monitor-item-list-{env_id}.json
│   ├── metric-raw-table.json
│   └── ...
│
├── tests/
│   ├── conftest.py
│   ├── test_envelope.py
│   ├── test_cache.py
│   ├── test_iam.py
│   ├── test_mock_client.py
│   ├── test_real_client.py       使用 respx mock httpx
│   ├── test_factory.py
│   ├── test_services.py
│   ├── test_api.py               FastAPI TestClient 集成测试
│   ├── test_plugins.py
│   ├── test_ftp_probe.py
│   └── test_fixture_safety.py    校验 fixtures 不含真实敏感信息
│
└── deploy/
    ├── Dockerfile
    ├── k8s-deployment.yaml
    ├── k8s-service.yaml
    ├── k8s-ingress.yaml
    ├── k8s-configmap.yaml
    └── k8s-secret-template.yaml  模板，不含真凭据
```

---

## Tasks 概览（24 个）

| # | 标题 | 阶段 | 估时 |
|---|---|---|---|
| 1 | 项目脚手架与工具链 | ① 后端骨架 | 30min |
| 2 | 配置 Settings 与环境变量 | ① | 20min |
| 3 | 统一响应壳 ApiEnvelope | ① | 20min |
| 4 | TTLCache 装饰器 | ① | 30min |
| 5 | IAM token 客户端 + 锁 | ② 适配层 | 1h |
| 6 | ApmClient 抽象基类 + Factory | ② | 40min |
| 7 | RealClient · CMDB 组（7 个 API） | ② | 1.5h |
| 8 | RealClient · 拓扑组（2 个 API） | ② | 30min |
| 9 | RealClient · 调用链组（9 个 API） | ② | 2h |
| 10 | RealClient · 视图指标组（6 个 API） | ② | 1.5h |
| 11 | RealClient · 告警组（2 个 API） | ② | 30min |
| 12 | MockClient 全部实现 + fixtures 占位 | ② | 1h |
| 13 | 5 个 service 编排层 | ② | 1.5h |
| 14 | 6 个 API router + FastAPI app | ② | 1.5h |
| 15 | 插件机制：Probe ABC + PluginManager | ③ 插件 | 40min |
| 16 | FTP 探针实现 + Nacos/SSL 占位 | ③ | 1h |
| 17 | 自定义监控 API 整合 | ③ | 20min |
| 18 | 前端集成：prototype → frontend，对接 /api/* | ④ 前端 | 2h |
| 19 | 前端错误降级 UI（degraded/stale 提示） | ④ | 40min |
| 20 | Dockerfile + 本地启动验证 | ⑤ 部署 | 30min |
| 21 | K8s manifests（5 个 YAML） | ⑤ | 40min |
| 22 | README + .env.example + .gitignore | ⑥ 文档 | 30min |
| 23 | fixtures 录制工具 + 脱敏校验 | ⑥ | 1h |
| 24 | CI 配置 + 自审清单 | ⑥ | 30min |

**总计：** 约 21 小时纯实施时间（不含调试）。按一天 7h 计约 3 个工作日的核心代码，加联调和打磨共 10-14 天与 spec 估算一致。

> 由于 Task 篇幅过长，每个 Task 的详细 step 拆分写在独立文件中。详见：
>
> - `2026-06-12-huawei-apm-fulllink-tasks-1-7.md`（基础设施 + CMDB API）
> - `2026-06-12-huawei-apm-fulllink-tasks-8-14.md`（其余 API + 编排 + 路由）
> - `2026-06-12-huawei-apm-fulllink-tasks-15-19.md`（插件 + 前端集成）
> - `2026-06-12-huawei-apm-fulllink-tasks-20-24.md`（部署 + 文档）

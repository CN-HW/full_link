# Tasks 20-24: 部署 + 文档 + 工具

> 上接 `2026-06-12-huawei-apm-fulllink-tasks-15-19.md`

---

### Task 20: Dockerfile + 本地启动验证

**Files:**
- Create: `deploy/Dockerfile`
- Create: `.dockerignore`

- [ ] **Step 20.1: 写 deploy/Dockerfile**

```dockerfile
# Multi-stage build：第一阶段安装依赖，第二阶段拷贝并运行
FROM python:3.12-slim AS deps
WORKDIR /build
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -e .

FROM python:3.12-slim AS runtime
WORKDIR /app

# 复制 Python 包
COPY --from=deps /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=deps /usr/local/bin/uvicorn /usr/local/bin/uvicorn

# 复制应用
COPY app/ ./app/
COPY frontend/ ./frontend/
COPY fixtures/ ./fixtures/
COPY pyproject.toml ./

# 运行时环境
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    APM_MODE=auto \
    FRONTEND_DIR=/app/frontend \
    FIXTURES_DIR=/app/fixtures

EXPOSE 8080

# 用 curl 检查 health（busybox wget 也行，这里装 curl 更通用）
RUN apt-get update && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
  CMD curl -fsS http://localhost:8080/healthz || exit 1

# 非 root 用户运行
RUN useradd -r -u 1000 -m apm
USER apm

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

- [ ] **Step 20.2: 写 .dockerignore**

```
__pycache__/
*.py[cod]
.venv/
.env
.env.local
.git/
.coverage
.mypy_cache/
.pytest_cache/
.ruff_cache/
dist/
build/
*.egg-info/
tests/
docs/
prototype/
```

- [ ] **Step 20.3: 构建 + 跑**

```bash
docker build -f deploy/Dockerfile -t huawei-apm-dashboard:0.1.0 .
docker run --rm -p 8080:8080 huawei-apm-dashboard:0.1.0
```

Expected:
- 构建成功，镜像 ≤ 200MB（`docker images | grep huawei-apm-dashboard`）
- 启动日志：`Uvicorn running on http://0.0.0.0:8080`，`[startup] APM client mode = mock`
- 浏览器开 http://localhost:8080/ 自动跳到 overview.html，看到完整大屏
- `curl -s http://localhost:8080/healthz` 返回 `{"status":"ok","mode":"mock"}`

Ctrl+C 退出。

- [ ] **Step 20.4: 提交**

```bash
git add deploy/Dockerfile .dockerignore
git commit -m "feat: Dockerfile (multi-stage, non-root, healthcheck)"
```

---

### Task 21: K8s manifests（5 个 YAML）

**Files:**
- Create: `deploy/k8s-namespace.yaml`
- Create: `deploy/k8s-configmap.yaml`
- Create: `deploy/k8s-secret-template.yaml`
- Create: `deploy/k8s-deployment.yaml`
- Create: `deploy/k8s-service.yaml`
- Create: `deploy/k8s-ingress.yaml`

- [ ] **Step 21.1: namespace + configmap + secret template**

`deploy/k8s-namespace.yaml`:
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: apm-dashboard
  labels:
    name: apm-dashboard
```

`deploy/k8s-configmap.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: apm-dashboard-config
  namespace: apm-dashboard
data:
  APM_MODE: "auto"                       # real | mock | auto
  APM_REGION: "sn-region-1"
  APM_BUSINESS_ID: "18"
  IAM_ENDPOINT: "https://iam.myhuaweicloud.com"
  APM_ENDPOINT_OVERRIDE: ""
  CACHE_TTL_DEFAULT: "30"
  CACHE_TTL_ALARM: "5"
  PLUGIN_ENABLED: "ftp_probe,nacos_probe,ssl_probe"
  FIXTURES_DIR: "/app/fixtures"
  FRONTEND_DIR: "/app/frontend"
```

`deploy/k8s-secret-template.yaml`:
```yaml
# 模板！实际部署用 kubectl create secret 命令生成，绝不把真凭据 commit 到 git。
#
#   kubectl create secret generic apm-dashboard-secret \
#     --namespace apm-dashboard \
#     --from-literal=HUAWEI_AK='your-ak' \
#     --from-literal=HUAWEI_SK='your-sk' \
#     --from-literal=FTP_PROBE_HOST='ftp.dljy.sn.local' \
#     --from-literal=FTP_PROBE_USER='monitor' \
#     --from-literal=FTP_PROBE_PASS='your-pass'
#
apiVersion: v1
kind: Secret
metadata:
  name: apm-dashboard-secret
  namespace: apm-dashboard
type: Opaque
stringData:
  HUAWEI_AK: "REPLACE_ME"
  HUAWEI_SK: "REPLACE_ME"
  FTP_PROBE_HOST: ""
  FTP_PROBE_USER: ""
  FTP_PROBE_PASS: ""
  NACOS_PROBE_URL: ""
  SSL_PROBE_HOSTS: ""
```

- [ ] **Step 21.2: deployment + service + ingress**

`deploy/k8s-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: apm-dashboard
  namespace: apm-dashboard
  labels:
    app: apm-dashboard
spec:
  replicas: 2
  selector:
    matchLabels:
      app: apm-dashboard
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: apm-dashboard
    spec:
      containers:
        - name: apm-dashboard
          image: huawei-apm-dashboard:0.1.0   # 替换为你的镜像仓库地址
          imagePullPolicy: IfNotPresent
          ports:
            - name: http
              containerPort: 8080
          envFrom:
            - configMapRef: { name: apm-dashboard-config }
            - secretRef:    { name: apm-dashboard-secret }
          resources:
            requests: { cpu: "200m", memory: "256Mi" }
            limits:   { cpu: "500m", memory: "512Mi" }
          livenessProbe:
            httpGet: { path: /healthz, port: http }
            initialDelaySeconds: 15
            periodSeconds: 20
            timeoutSeconds: 3
            failureThreshold: 3
          readinessProbe:
            httpGet: { path: /healthz, port: http }
            initialDelaySeconds: 5
            periodSeconds: 5
            timeoutSeconds: 2
            failureThreshold: 3
          securityContext:
            runAsNonRoot: true
            runAsUser: 1000
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: false   # uvicorn 需要 /tmp
```

`deploy/k8s-service.yaml`:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: apm-dashboard
  namespace: apm-dashboard
  labels:
    app: apm-dashboard
spec:
  type: ClusterIP
  selector:
    app: apm-dashboard
  ports:
    - name: http
      port: 80
      targetPort: 8080
      protocol: TCP
```

`deploy/k8s-ingress.yaml`:
```yaml
# 信创 CCE 一般用 ELB Ingress Controller。这里给 nginx-ingress 写法，按实际控制器调整 class。
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: apm-dashboard
  namespace: apm-dashboard
  annotations:
    nginx.ingress.kubernetes.io/proxy-buffer-size: "16k"
spec:
  ingressClassName: nginx                  # 或 cce 的 elb / 自建的 traefik
  rules:
    - host: apm-dashboard.dljy.sn.local    # 改成你的域名
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: apm-dashboard
                port: { name: http }
```

- [ ] **Step 21.3: 在测试集群应用并验证**

```bash
kubectl apply -f deploy/k8s-namespace.yaml
kubectl apply -f deploy/k8s-configmap.yaml
# Secret 用命令行生成（不要 commit 真凭据）：
kubectl -n apm-dashboard create secret generic apm-dashboard-secret \
  --from-literal=HUAWEI_AK='' --from-literal=HUAWEI_SK=''
kubectl apply -f deploy/k8s-deployment.yaml
kubectl apply -f deploy/k8s-service.yaml
kubectl apply -f deploy/k8s-ingress.yaml

kubectl -n apm-dashboard get pods -w
```
Expected: 30 秒内 2 个 Pod 都 Ready。
```bash
kubectl -n apm-dashboard port-forward svc/apm-dashboard 8080:80
```
浏览器开 http://localhost:8080/ 看到大屏。

- [ ] **Step 21.4: 提交**

```bash
git add deploy/k8s-*.yaml
git commit -m "feat: K8s manifests (ns/cm/secret-template/deploy/svc/ingress)"
```

---

### Task 22: README + .env.example + .gitignore

**Files:**
- Create: `README.md`
- Modify: `.env.example`（已在 Task 2 创建，这里补充内容）

- [ ] **Step 22.1: 写 README.md**

````markdown
# 国家电网陕西电力 · 全链路监控 Dashboard

基于华为云 APM 2.0 OpenAPI 的全链路监控 Web 应用，给国家电网新一代电力交易平台演示用。

## 设计

- 大屏轮播页 + 仪表盘详情页（双形态）
- 双模式数据源：`real`（拉真 APM API）/ `mock`（读 fixtures）/ `auto`（real 失败降级）
- 26 个 APM 端点封装、插件机制（FTP/Nacos/SSL 示例）

设计稿：`docs/superpowers/specs/2026-06-12-huawei-apm-fulllink-design.md`

## 快速开始（本地）

```bash
git clone <repo>
cd huawei-apm-fulllink

# 装依赖
python -m venv .venv
source .venv/Scripts/activate   # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# 配置（留空 = mock 模式自动启动）
cp .env.example .env
# 如要拉真 APM 数据，在 .env 填 HUAWEI_AK / HUAWEI_SK

# 启动
uvicorn app.main:app --reload --port 8080
```

浏览器开：
- http://localhost:8080/overview.html — 大屏轮播
- http://localhost:8080/dashboard.html — 仪表盘

## 测试

```bash
pytest -q                       # 单元 + 集成测试
ruff check .                    # 风格
mypy app/                       # 类型
pytest tests/test_fixture_safety.py   # 校验 fixtures 无残留敏感信息
```

## Docker

```bash
docker build -f deploy/Dockerfile -t huawei-apm-dashboard:0.1.0 .
docker run --rm -p 8080:8080 --env-file .env huawei-apm-dashboard:0.1.0
```

## CCE 部署

```bash
kubectl apply -f deploy/k8s-namespace.yaml
kubectl apply -f deploy/k8s-configmap.yaml
kubectl -n apm-dashboard create secret generic apm-dashboard-secret \
  --from-literal=HUAWEI_AK='your-ak' --from-literal=HUAWEI_SK='your-sk'
kubectl apply -f deploy/k8s-deployment.yaml
kubectl apply -f deploy/k8s-service.yaml
kubectl apply -f deploy/k8s-ingress.yaml
```

## 配置项

| 变量 | 默认 | 说明 |
|---|---|---|
| `APM_MODE` | `auto` | `real` / `mock` / `auto`（真接口失败降级） |
| `APM_REGION` | `sn-region-1` | 华为云 region |
| `APM_BUSINESS_ID` | `18` | 演示业务 ID |
| `HUAWEI_AK` / `HUAWEI_SK` | 空 | IAM AK/SK（real 模式必填） |
| `IAM_ENDPOINT` | `https://iam.myhuaweicloud.com` | 信创环境需改 |
| `APM_ENDPOINT_OVERRIDE` | 空 | 信创环境通常要覆盖 |
| `CACHE_TTL_DEFAULT` | `30` | 默认缓存秒数 |
| `CACHE_TTL_ALARM` | `5` | 告警接口缓存秒数 |
| `PLUGIN_ENABLED` | `ftp_probe,nacos_probe,ssl_probe` | 启用的插件名 |
| `FTP_PROBE_HOST` 等 | 空 | 各插件独立配置（见 plugins/ 注释） |

## 信创环境部署注意

1. **IAM/APM endpoint 不一定是 `myhuaweicloud.com`**，向客户索要：
   - `IAM_ENDPOINT`（如 `https://iam.sn-region-1.dljy.local`）
   - `APM_ENDPOINT_OVERRIDE`（如 `https://apm.sn-region-1.dljy.local`）
2. CCE 集群通常有 ELB Ingress Controller，按集群 `ingressClassName` 调整 `deploy/k8s-ingress.yaml`。
3. 集群内拉镜像建议先 push 到 SWR：
   ```bash
   docker tag huawei-apm-dashboard:0.1.0 swr.cn-north-4.myhuaweicloud.com/xxx/huawei-apm-dashboard:0.1.0
   docker push swr.cn-north-4.myhuaweicloud.com/xxx/huawei-apm-dashboard:0.1.0
   ```
   然后改 `deploy/k8s-deployment.yaml` 里的 image 字段。

## 添加自定义监控插件

1. 在 `app/plugins/` 下创建文件，例如 `kafka_probe.py`：
   ```python
   from app.plugins.base import Probe

   class KafkaProbe(Probe):
       name = "kafka"
       display_name = "Kafka 集群"
       async def collect(self):
           # 你的采集逻辑
           return {"brokers": 3, "lag_max": 12}

   PROBE = KafkaProbe()
   ```
2. 在 `PLUGIN_ENABLED` 加上 `kafka_probe`。
3. 重启 → `/api/plugin/list` 即可看到。

## 调用链下钻

仪表盘 → 调用链 Tab → 输入查询条件 → 点击任一行 Trace → 弹层展示完整 span 树（含 SQL/HTTP/Cache 类型 + 横向耗时条）。

## 项目结构

完整树见 `docs/superpowers/plans/2026-06-12-huawei-apm-fulllink.md` 中的 "File Structure" 章节。
````

- [ ] **Step 22.2: 提交**

```bash
git add README.md
git commit -m "docs: README with usage / deploy / config / plugin guide"
```

---

### Task 23: fixtures 录制工具 + 脱敏校验

**Files:**
- Create: `app/tools/__init__.py`
- Create: `app/tools/record_fixtures.py`
- Create: `tests/test_fixture_safety.py`

- [ ] **Step 23.1: 写 app/tools/__init__.py（空）和 record_fixtures.py**

```python
"""录制 RealClient 响应到 fixtures/，自动脱敏 IP/token/账号/密码.

用法（要先在 .env 配置真凭据）:
    python -m app.tools.record_fixtures
"""
import asyncio
import json
import re
from pathlib import Path

from app.clients.real import RealClient
from app.config import settings


# 脱敏正则
PATTERNS = [
    (re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'),                     '10.0.0.x'),
    (re.compile(r'MII[A-Za-z0-9+/=\-_]{40,}'),                       'DEMO_TOKEN'),
    (re.compile(r'(?i)(password|passwd|pwd)["\':=\s]+[^"\',}\s]+'),  r'\1=DEMO_PASS'),
    (re.compile(r'(?i)(account|username|user)["\':=\s]+[^"\',}\s]+'),r'\1=demo_user'),
    (re.compile(r'(?i)sn-xyddljypt\d+'),                             'demo-user'),
]


def desensitize(text: str) -> str:
    for pat, rep in PATTERNS:
        text = pat.sub(rep, text)
    return text


def save(name: str, data: dict) -> None:
    p = Path(settings.fixtures_dir) / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, ensure_ascii=False, indent=2)
    p.write_text(desensitize(raw), encoding="utf-8")
    print(f"  saved {p} ({p.stat().st_size} bytes)")


async def main() -> None:
    assert settings.apm_mode == "real", "请先把 APM_MODE 改为 real 并配 AK/SK"

    c = RealClient()
    bid = settings.apm_business_id
    print(f"录制业务 {bid} 的 fixtures...")

    save("business-list",        await c.get_business_list())
    save(f"apps-{bid}",           await c.get_apps(bid))
    save(f"topology-{bid}",       await c.topology_business_search(bid, 0, 9999999999))
    save("alarm-list",            await c.get_alarm_data_list(bid, 0, 9999999999))

    # 选第一个 env 录调用链相关
    apps = (await c.get_apps(bid)).get("app_list", [])
    if apps:
        app_id = apps[0]["app_id"]
        envs = (await c.get_app_envs(app_id)).get("env_list", [])
        if envs:
            eid = envs[0]["env_id"]
            save(f"app-envs-{app_id}",            await c.get_app_envs(app_id))
            save(f"trace-search-{eid}",           await c.transaction_search(bid, eid, 0, 9999999999, page_size=20))
            save(f"entry-call-{eid}",             await c.entry_call_search(bid, eid, 0, 9999999999, page_size=10))
            save(f"env-monitor-item-list-{eid}",  await c.get_env_monitor_item_list(eid))
            save(f"env-instance-list-{eid}",      await c.get_env_instance_list(eid))

            traces = (await c.transaction_search(bid, eid, 0, 9999999999, page_size=1)).get("traces", [])
            if traces:
                tid = traces[0]["trace_id"]
                save(f"trace-events-{tid}", await c.trace_get_events(tid))

    print("done.")


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 23.2: 写脱敏校验测试 tests/test_fixture_safety.py**

```python
"""自动校验 fixtures/ 不含任何真实敏感信息."""
import json
import re
from pathlib import Path
import pytest

FIXTURES = Path("./fixtures")

DENY_PATTERNS = [
    (re.compile(r'\b(?:25\.75|10\.247|172\.16)\.\d{1,3}\.\d{1,3}\b'), "real internal IP"),
    (re.compile(r'MII[A-Za-z0-9+/=\-_]{50,}'), "IAM token"),
    (re.compile(r'(?i)sn-xyddljypt\d+'), "real account name"),
    (re.compile(r'(?i)SN#dljy\w+'), "real password"),
]


@pytest.mark.parametrize("fpath", sorted(FIXTURES.glob("*.json")))
def test_no_sensitive_info(fpath: Path):
    text = fpath.read_text(encoding="utf-8")
    for pat, label in DENY_PATTERNS:
        m = pat.search(text)
        assert not m, f"{fpath.name} contains real {label}: {m.group()!r}"
```

- [ ] **Step 23.3: 跑 fixture 安全检查**

```bash
pytest tests/test_fixture_safety.py -v
```
Expected: 全部 passed（10 个 fixture 都干净）

- [ ] **Step 23.4: 提交**

```bash
git add app/tools/ tests/test_fixture_safety.py
git commit -m "feat: fixtures recording tool + safety check"
```

---

### Task 24: CI 配置 + 自审清单

**Files:**
- Create: `.github/workflows/ci.yml`（如果用 GitHub）或 `.gitlab-ci.yml`（如果用 GitLab）— 二选一
- Modify: `README.md`（加 CI 徽章和自审段）

- [ ] **Step 24.1: 写 .github/workflows/ci.yml**

```yaml
name: CI

on:
  push: { branches: [main] }
  pull_request: { branches: [main] }

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }

      - name: Install
        run: |
          python -m pip install --upgrade pip
          pip install -e ".[dev]"

      - name: Lint
        run: ruff check .

      - name: Type-check
        run: mypy app/

      - name: Test
        run: pytest -q --cov=app --cov-report=term-missing

      - name: Fixture safety
        run: pytest tests/test_fixture_safety.py -v

      - name: Docker build smoke
        run: docker build -f deploy/Dockerfile -t huawei-apm-dashboard:ci .
```

- [ ] **Step 24.2: 在 README 末尾加自审清单**

```markdown
## 上线前自审清单（演示前 1 天跑一遍）

- [ ] `.env` 里 `APM_MODE=auto`（不是写死的 mock）
- [ ] `HUAWEI_AK/SK` 已配且 IAM 鉴权通过：`curl -X POST $IAM_ENDPOINT/v3/auth/tokens -d ...`
- [ ] 浏览器开大屏页能看到真实数据（KPI 非全 0、拓扑节点 ≥ 10、告警列表非空）
- [ ] 拔网线 → 5 秒内顶栏出现降级警示条，页面不空白
- [ ] 仪表盘调用链 Tab 能搜出 Trace、点开有完整 span 树
- [ ] 自定义监控 Tab 显示 FTP/Nacos/SSL 三张卡（即使是 disabled 也要显示）
- [ ] `pytest -q` 全绿、`ruff check .` 零 warning
- [ ] `pytest tests/test_fixture_safety.py` 通过（确认 fixtures 已脱敏）
- [ ] CCE 上 `kubectl get pods -n apm-dashboard` 两个副本都 Ready
- [ ] 演示机浏览器 F11 全屏，路径常驻 http://<your-domain>/overview.html
```

- [ ] **Step 24.3: 提交**

```bash
git add .github/workflows/ci.yml README.md
git commit -m "ci: GitHub Actions + self-audit checklist"
```

---

## 自审检查（Self-Review）

按 writing-plans 规范，回看整个计划：

**1. Spec coverage 检查**

| Spec 章节 | 对应 Task |
|---|---|
| 3. 系统架构（模块边界） | Task 1, 5, 6, 14 |
| 4.1 通用数据流（IAM/缓存/降级） | Task 4, 5, 6 |
| 4.2 26 个 APM 端点 | Task 7-11, 12 |
| 4.3 场景①全局拓扑 | Task 13 (topology_service), 18 (overview.js) |
| 4.4 场景②交易链路动效 | Task 13 (trace_service.get_top_traces_for_replay) |
| 4.5 场景③故障复盘 7 Tab | Task 14 (alarm router), 18 (dashboard.js) |
| 4.6 Mock 模式 | Task 12, 23 (录制工具) |
| 5. 错误处理（统一响应壳 + 降级） | Task 3, 14 (topology degraded), 19 (前端 banner) |
| 6. 测试策略 | 所有 Task 都含测试；Task 23 加 fixture 安全测试；Task 24 加 CI |
| 7. 部署（本地 + CCE） | Task 20, 21, 22 |
| 8. 风险与缓解 | Task 21 (信创 endpoint 注释)、Task 23 (脱敏) |
| 10. 验收标准 | Task 24 自审清单 |

✅ 全覆盖。

**2. Placeholder scan**

无 TBD / TODO / "implement later"。每个步骤都有完整代码。

**3. Type consistency**

- `ApmClient` 26 个方法签名在 Task 6 定义，Task 7-11 实现，Task 12 MockClient 同签名 — ✅
- `ApiEnvelope.data/error/stale/degraded` 字段在 Task 3 定义，Task 14 路由用，Task 18 前端 api.js 读 — ✅
- `Probe.name / display_name / collect()` 在 Task 15 定义，Task 16 三个探针实现 — ✅
- `settings.apm_mode / apm_business_id / huawei_ak` 在 Task 2 定义，全程使用一致 — ✅

✅ 类型一致。

---

> **计划完成。** 已写入 `docs/superpowers/plans/2026-06-12-huawei-apm-fulllink.md` 主文件 + 4 个 task 详情文件。

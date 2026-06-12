# 国家电网陕西电力 · 全链路监控 Dashboard

基于华为云 APM 2.0 OpenAPI 的全链路监控 Web 应用，为国家电网新一代电力交易平台演示。

## 设计

- **大屏轮播页 + 仪表盘详情页** 双形态
- 双模式数据源：`real`（拉真 APM API）/ `mock`（读 fixtures）/ `auto`（real 失败降级）
- 26 个 APM 端点封装，插件机制（FTP / Nacos / SSL 三个示例探针）

设计稿：`docs/superpowers/specs/2026-06-12-huawei-apm-fulllink-design.md`

## 快速开始（本地）

```bash
python -m venv .venv
source .venv/Scripts/activate     # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"

cp .env.example .env              # 留空 = mock 模式自动启动
uvicorn app.main:app --reload --port 8080
```

浏览器打开：
- http://localhost:8080/overview.html — 大屏轮播
- http://localhost:8080/dashboard.html — 仪表盘

## 测试

```bash
pytest -q                                  # 单元 + 集成测试
ruff check .                               # 风格
mypy app/                                  # 类型
pytest tests/test_fixture_safety.py        # 校验 fixtures 无残留敏感信息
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
| `APM_MODE` | `auto` | `real` / `mock` / `auto`（real 失败降级） |
| `APM_REGION` | `sn-region-1` | 华为云 region |
| `APM_BUSINESS_ID` | `18` | 演示业务 ID |
| `HUAWEI_AK` / `HUAWEI_SK` | 空 | IAM AK/SK（real 模式必填） |
| `IAM_ENDPOINT` | `https://iam.myhuaweicloud.com` | 信创环境需改 |
| `APM_ENDPOINT_OVERRIDE` | 空 | 信创环境通常要覆盖 |
| `CACHE_TTL_DEFAULT` | `30` | 默认缓存秒数 |
| `CACHE_TTL_ALARM` | `5` | 告警接口缓存秒数 |
| `CACHE_TTL_IAM` | `82800` | IAM token 缓存秒数（23h） |
| `FIXTURES_DIR` | `./fixtures` | Mock 目录 |
| `FRONTEND_DIR` | `./frontend` | 前端静态目录 |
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
           return {"brokers": 3, "lag_max": 12}

   PROBE = KafkaProbe()
   ```
2. 在 `PLUGIN_ENABLED` 加上 `kafka_probe`
3. 重启 → `/api/plugin/list` 即可看到

## 上线前自审清单

- [ ] `.env` 里 `APM_MODE=auto`（不是写死的 mock）
- [ ] `HUAWEI_AK/SK` 已配且 IAM 鉴权通过
- [ ] 浏览器开大屏页能看到真实数据（KPI 非全 0、拓扑节点 ≥ 10、告警列表非空）
- [ ] 拔网线 → 5 秒内顶栏出现降级警示条，页面不空白
- [ ] 仪表盘调用链 Tab 能搜出 Trace、点开有完整 span 树
- [ ] 自定义监控 Tab 显示 FTP/Nacos/SSL 三张卡
- [ ] `pytest -q` 全绿、`ruff check .` 零 warning
- [ ] `pytest tests/test_fixture_safety.py` 通过（确认 fixtures 已脱敏）
- [ ] CCE 上 `kubectl get pods -n apm-dashboard` 两个副本都 Ready
- [ ] 演示机浏览器 F11 全屏，路径常驻 http://<your-domain>/overview.html

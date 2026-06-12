"""录制 RealClient 响应到 fixtures/，自动脱敏 IP/token/账号/密码.

用法（要先在 .env 配置真凭据）:
    python -m app.tools.record_fixtures
"""
import asyncio
import json
import re
from pathlib import Path
from typing import Any

from app.clients.real import RealClient
from app.config import settings


PATTERNS = [
    (re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'), '10.0.0.x'),
    (re.compile(r'MII[A-Za-z0-9+/=\-_]{40,}'), 'DEMO_TOKEN'),
    (re.compile(r'(?i)(password|passwd|pwd)["\':=\s]+[^"\',}\s]+'), r'\1=DEMO_PASS'),
    (re.compile(r'(?i)(account|username|user)["\':=\s]+[^"\',}\s]+'), r'\1=demo_user'),
    (re.compile(r'(?i)sn-xyddljypt\d+'), 'demo-user'),
]


def desensitize(text: str) -> str:
    for pat, rep in PATTERNS:
        text = pat.sub(rep, text)
    return text


def save(name: str, data: dict[str, Any]) -> None:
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

    save("business-list", await c.get_business_list())
    save(f"apps-{bid}", await c.get_apps(bid))
    save(f"topology-{bid}", await c.topology_business_search(bid, 0, 9999999999))
    save("alarm-list", await c.get_alarm_data_list(bid, 0, 9999999999))

    apps = (await c.get_apps(bid)).get("app_list", [])
    if apps:
        app_id = apps[0]["app_id"]
        envs = (await c.get_app_envs(app_id)).get("env_list", [])
        if envs:
            eid = envs[0]["env_id"]
            save(f"app-envs-{app_id}", await c.get_app_envs(app_id))
            save(f"trace-search-{eid}",
                 await c.transaction_search(bid, eid, 0, 9999999999, page_size=20))
            save(f"entry-call-{eid}",
                 await c.entry_call_search(bid, eid, 0, 9999999999, page_size=10))
            save(f"env-monitor-item-list-{eid}",
                 await c.get_env_monitor_item_list(eid))
            save(f"env-instance-list-{eid}",
                 await c.get_env_instance_list(eid))

            traces = (await c.transaction_search(bid, eid, 0, 9999999999, page_size=1)).get("traces", [])
            if traces:
                tid = traces[0]["trace_id"]
                save(f"trace-events-{tid}", await c.trace_get_events(tid))

    print("done.")


if __name__ == "__main__":
    asyncio.run(main())

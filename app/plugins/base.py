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

    def describe(self) -> dict[str, Any]:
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

    async def collect_all(self) -> list[dict[str, Any]]:
        """并发跑所有探针；单个失败不影响兄弟。"""

        async def one(p: Probe) -> dict[str, Any]:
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
        """按 settings.plugin_list 动态 import 模块；模块需在文件级实例化 PROBE 变量。"""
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

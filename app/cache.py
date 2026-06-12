"""异步 TTL 缓存装饰器，按 namespace 隔离，方便单独清理."""
import asyncio
import functools
import json
from collections.abc import Awaitable, Callable
from typing import Any

from cachetools import TTLCache

_caches: dict[str, TTLCache[Any, Any]] = {}
_locks: dict[str, asyncio.Lock] = {}

DEFAULT_MAXSIZE = 512


def _get_cache(namespace: str, ttl: int) -> TTLCache[Any, Any]:
    if namespace not in _caches:
        _caches[namespace] = TTLCache(maxsize=DEFAULT_MAXSIZE, ttl=ttl)
        _locks[namespace] = asyncio.Lock()
    return _caches[namespace]


def _make_key(args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    return json.dumps([args, sorted(kwargs.items())], default=str, sort_keys=True)


def async_cached(ttl: int = 30, namespace: str = "default") -> Callable[..., Any]:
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
                if key in cache:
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


def cache_stats() -> dict[str, dict[str, Any]]:
    return {ns: {"size": len(c), "maxsize": c.maxsize, "ttl": c.ttl} for ns, c in _caches.items()}

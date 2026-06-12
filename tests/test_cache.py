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

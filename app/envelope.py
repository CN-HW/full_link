"""统一 API 响应壳：所有 /api/* 端点返回此结构."""
from typing import Any, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiEnvelope[T](BaseModel):
    """通用响应壳。前端只需读 data / error，可选看 stale / degraded 标记。"""
    data: T | None = None
    stale: bool = False            # 数据是上次缓存（real 失败时降级到旧值）
    degraded: bool = False         # 已降级到 mock 或部分接口失败
    error: str | None = None       # 人类可读错误消息
    error_code: str | None = None  # 机器可读错误码


def ok(data: Any) -> ApiEnvelope[Any]:
    return ApiEnvelope(data=data)


def stale(data: Any, reason: str = "cached") -> ApiEnvelope[Any]:
    return ApiEnvelope(data=data, stale=True, degraded=True, error=reason)


def degraded(data: Any, reason: str) -> ApiEnvelope[Any]:
    return ApiEnvelope(data=data, degraded=True, error=reason)


def error(msg: str, code: str | None = None) -> ApiEnvelope[Any]:
    return ApiEnvelope(data=None, error=msg, error_code=code)

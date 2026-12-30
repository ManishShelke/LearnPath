"""Sliding-window rate limiter with optional Redis backing and in-memory fallback."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import HTTPException, Request, status

from app.core.config import settings


class RateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._redis = None
        self._redis_checked = False

    def _get_redis(self):
        if self._redis_checked:
            return self._redis
        self._redis_checked = True
        if settings.REDIS_URL:
            try:
                import redis  # type: ignore

                client = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None
        return self._redis

    def check(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        r = self._get_redis()
        if r is not None:
            try:
                now_bucket = int(time.time() // window_seconds)
                rk = f"lp:rl:{key}:{now_bucket}"
                count = r.incr(rk)
                if count == 1:
                    r.expire(rk, window_seconds + 2)
                return count <= limit
            except Exception:
                pass

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= limit:
                return False
            dq.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = RateLimiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(
    request: Request,
    scope: str = "api",
    limit: Optional[int] = None,
    window_seconds: int = 60,
) -> None:
    if settings.APP_ENV.lower() == "testing":
        return
    max_req = limit if limit is not None else settings.RATE_LIMIT_REQUESTS_PER_MINUTE
    key = f"{scope}:{client_ip(request)}"
    if not rate_limiter.check(key, max_req, window_seconds):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a moment and try again.",
        )

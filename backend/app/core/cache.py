"""Optional Redis cache with seamless in-memory TTL fallback."""

from __future__ import annotations

import json
import threading
import time
from typing import Any, Optional

from app.core.config import settings


class CacheBackend:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._store: dict[str, tuple[float, str]] = {}
        self._redis = None
        self._checked = False

    def _get_redis(self):
        if self._checked:
            return self._redis
        self._checked = True
        if settings.REDIS_URL:
            try:
                import redis  # type: ignore

                client = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None
        return self._redis

    def get(self, key: str) -> Optional[Any]:
        r = self._get_redis()
        if r is not None:
            try:
                raw = r.get(f"lp:cache:{key}")
                return json.loads(raw) if raw else None
            except Exception:
                pass
        with self._lock:
            item = self._store.get(key)
            if not item:
                return None
            exp, raw = item
            if time.monotonic() > exp:
                self._store.pop(key, None)
                return None
            return json.loads(raw)

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        raw = json.dumps(value, default=str)
        r = self._get_redis()
        if r is not None:
            try:
                r.setex(f"lp:cache:{key}", ttl_seconds, raw)
                return
            except Exception:
                pass
        with self._lock:
            self._store[key] = (time.monotonic() + ttl_seconds, raw)

    def delete(self, key: str) -> None:
        r = self._get_redis()
        if r is not None:
            try:
                r.delete(f"lp:cache:{key}")
            except Exception:
                pass
        with self._lock:
            self._store.pop(key, None)

    @property
    def backend_name(self) -> str:
        return "redis" if self._get_redis() is not None else "in_memory"


cache = CacheBackend()

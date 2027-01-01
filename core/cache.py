"""Redis cache with a bounded in-process fallback for Lite deployments."""
from __future__ import annotations

import os
import threading
import time
from typing import Any

from redis import Redis
from redis.exceptions import RedisError


class MemoryCache:
    def __init__(self, max_items: int = 5000) -> None:
        self._items: dict[str, tuple[float, Any]] = {}
        self._lock = threading.RLock()
        self._max_items = max_items

    def get(self, key: str) -> Any | None:
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at <= time.monotonic():
                self._items.pop(key, None)
                return None
            return value

    def set(self, key: str, value: Any, ttl: int = 60) -> None:
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        with self._lock:
            if len(self._items) >= self._max_items:
                expired = [k for k, (expires, _) in self._items.items() if expires <= time.monotonic()]
                for old_key in expired:
                    self._items.pop(old_key, None)
                if len(self._items) >= self._max_items:
                    self._items.pop(next(iter(self._items)))
            self._items[key] = (time.monotonic() + ttl, value)

    def delete(self, key: str) -> None:
        with self._lock:
            self._items.pop(key, None)


class Cache:
    def __init__(self, redis_url: str | None = None) -> None:
        self._memory = MemoryCache()
        self._redis: Redis | None = None
        url = redis_url or os.getenv("REDIS_URL", "").strip()
        if url:
            candidate = Redis.from_url(url, decode_responses=True, socket_connect_timeout=1, socket_timeout=1)
            try:
                candidate.ping()
                self._redis = candidate
            except RedisError:
                candidate.close()

    @property
    def backend(self) -> str:
        return "redis" if self._redis is not None else "memory"

    def get(self, key: str) -> str | None:
        if self._redis is not None:
            try:
                return self._redis.get(key)
            except RedisError:
                self._redis = None
        return self._memory.get(key)

    def set(self, key: str, value: str, ttl: int = 60) -> None:
        if self._redis is not None:
            try:
                self._redis.setex(key, ttl, value)
                return
            except RedisError:
                self._redis = None
        self._memory.set(key, value, ttl)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            try:
                self._redis.delete(key)
            except RedisError:
                self._redis = None
        self._memory.delete(key)

    def close(self) -> None:
        if self._redis is not None:
            self._redis.close()
            self._redis = None

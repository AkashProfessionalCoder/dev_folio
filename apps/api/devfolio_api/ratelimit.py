"""A small in-process sliding-window rate limiter.

Good enough for a single API process. Behind several workers, put a shared
limiter (for example at the reverse proxy) in front of /api/auth as well.
"""
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request, status


class RateLimiter:
    def __init__(self, limit: int, window_seconds: float):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts, try again in a minute")
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def __call__(self, request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        self.check(f"{request.url.path}:{client}")


auth_limiter = RateLimiter(limit=10, window_seconds=60)
upload_limiter = RateLimiter(limit=30, window_seconds=60)
import_limiter = RateLimiter(limit=10, window_seconds=60)

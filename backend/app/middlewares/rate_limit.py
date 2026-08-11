"""Simple in-process sliding-window rate limiter (MVP)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, Optional, Tuple

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config.settings import settings


class _WindowCounter:
    def __init__(self) -> None:
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: float = 60.0) -> Tuple[bool, int, int]:
        """
        Record a hit. Returns (allowed, remaining, retry_after_seconds).
        """
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= limit:
                retry = int(max(1, window_seconds - (now - q[0])))
                return False, 0, retry
            q.append(now)
            remaining = max(0, limit - len(q))
            return True, remaining, 0


_counter = _WindowCounter()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def _limit_for_path(path: str) -> int:
    prefix = settings.api_v1_prefix.rstrip("/")
    if path.startswith(f"{prefix}/auth/login") or path.startswith(f"{prefix}/auth/register"):
        return settings.rate_limit_auth_per_minute
    if path.startswith(f"{prefix}/auth/refresh"):
        return settings.rate_limit_auth_per_minute
    if path.startswith(f"{prefix}/iot"):
        return settings.rate_limit_iot_per_minute
    return settings.rate_limit_default_per_minute


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP rate limiting for auth and IoT hot paths."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not settings.rate_limit_enabled:
            return await call_next(request)

        path = request.url.path
        # Skip docs / health noise
        if path in {"/", "/docs", "/redoc", "/openapi.json"} or path.endswith("/health"):
            return await call_next(request)

        limit = _limit_for_path(path)
        ip = _client_ip(request)
        key = f"{ip}:{path.split('?')[0]}"
        # Bucket by route group for auth/iot to avoid per-path explosion
        if f"{settings.api_v1_prefix.rstrip('/')}/auth" in path:
            key = f"{ip}:auth"
        elif f"{settings.api_v1_prefix.rstrip('/')}/iot" in path:
            station = request.headers.get("x-station-id") or "anon"
            key = f"{ip}:iot:{station}"

        allowed, remaining, retry_after = _counter.hit(key, limit)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "code": "rate_limit_exceeded",
                    "detail": "Trop de requêtes. Réessayez plus tard.",
                    "retry_after": retry_after,
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response

"""
Simple in-memory fixed-window rate limiter (Section 26 — "rate limiting
where appropriate").

Deliberately minimal: no external dependency (e.g. slowapi/redis) since a
single-process research prototype doesn't need distributed rate limiting.
Limits POST requests to the analysis endpoints per client IP. Swap this
for a proper distributed limiter (Redis-backed) before any multi-worker
or multi-instance production deployment.
"""
import time
import threading
from collections import defaultdict, deque
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

RATE_LIMITED_PREFIXES = ("/api/analyze",)
WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 30

_lock = threading.Lock()
_hits = defaultdict(deque)  # ip -> deque[timestamp]


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if request.method == "POST" and path.startswith(RATE_LIMITED_PREFIXES):
            client_ip = request.client.host if request.client else "unknown"
            now = time.time()
            with _lock:
                window = _hits[client_ip]
                while window and now - window[0] > WINDOW_SECONDS:
                    window.popleft()
                if len(window) >= MAX_REQUESTS_PER_WINDOW:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": f"Rate limit exceeded: max {MAX_REQUESTS_PER_WINDOW} analysis requests per {WINDOW_SECONDS}s. Please slow down."},
                    )
                window.append(now)
        return await call_next(request)

import asyncio
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_minute: int = 120) -> None:
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()

        async with self._lock:
            bucket = self._buckets[client]
            while bucket and now - bucket[0] > 60:
                bucket.popleft()
            if len(bucket) >= self.requests_per_minute:
                return Response("Rate limit exceeded", status_code=429)
            bucket.append(now)

        return await call_next(request)


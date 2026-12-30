import time
from collections import Counter

from fastapi import Request

from shared.application.exceptions import TooManyRequests


class RateLimit:
    """At most `limit` requests per window from one address to one host."""

    # shortcut: counts in this process, move to Redis when the server runs more than one
    def __init__(self, limit: int, seconds: int):
        self.limit, self.seconds = limit, seconds
        self._hits: Counter[tuple] = Counter()
        self._window = 0

    async def __call__(self, request: Request) -> None:
        window = int(time.monotonic() // self.seconds)
        if window != self._window:
            self._hits.clear()
            self._window = window
        key = (request.client and request.client.host, request.url.hostname)
        self._hits[key] += 1
        if self._hits[key] > self.limit:
            raise TooManyRequests(msg="Забагато спроб, зачекайте трохи")

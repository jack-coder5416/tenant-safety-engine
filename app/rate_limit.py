from collections import defaultdict, deque
from dataclasses import dataclass, field
from time import monotonic


@dataclass
class RateLimitState:
    limit: int
    window_seconds: int
    requests: defaultdict[str, deque[float]] = field(default_factory=lambda: defaultdict(deque))

    def allow(self, key: str) -> bool:
        now = monotonic()
        window_start = now - self.window_seconds
        requests = self.requests[key]
        while requests and requests[0] <= window_start:
            requests.popleft()
        if len(requests) >= self.limit:
            return False
        requests.append(now)
        return True

    def remaining(self, key: str) -> int:
        now = monotonic()
        window_start = now - self.window_seconds
        requests = self.requests[key]
        while requests and requests[0] <= window_start:
            requests.popleft()
        return max(0, self.limit - len(requests))


class RequestRateLimiter:
    _buckets: defaultdict[str, deque[float]] = defaultdict(deque)

    def __init__(self, limit: int, window_seconds: int) -> None:
        if limit < 1 or window_seconds < 1:
            raise ValueError("Rate limit configuration must be positive")
        self.window_seconds = window_seconds
        self.limit = limit
        self._state = RateLimitState(limit, window_seconds)
        self._state.requests = self._buckets

    def check(self, api_key: str) -> tuple[bool, int]:
        return self._state.allow(api_key), self._state.remaining(api_key)

    def is_limited(self, api_key: str) -> bool:
        allowed, _ = self.check(api_key)
        return not allowed

    def remaining(self, api_key: str) -> int:
        return self._state.remaining(api_key)

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import Request

LOGGER = logging.getLogger(__name__)


@contextmanager
def observed_request(request: Request) -> Iterator[str]:
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid4())
    request.state.correlation_id = correlation_id
    started_at = perf_counter()
    try:
        yield correlation_id
    finally:
        latency_ms = round((perf_counter() - started_at) * 1000, 2)
        LOGGER.info(
            "request completed method=%s path=%s status=%s latency_ms=%s correlation_id=%s",
            request.method,
            request.url.path,
            getattr(request.state, "response_status", "UNKNOWN"),
            latency_ms,
            correlation_id,
        )

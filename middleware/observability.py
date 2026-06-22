"""
Observability middleware.

1. Structured access logging (method, path, status, latency, ip)
2. Prometheus metrics (request count, latency histograms)
"""
from __future__ import annotations

import time

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from india_fixed_income.core.settings import get_settings
from india_fixed_income.monitoring.metrics import (
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS_TOTAL,
    metrics_enabled,
)

logger = structlog.get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Structured access log for every request."""

    _SKIP_PATHS = {"/health", "/metrics", "/favicon.ico"}

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in self._SKIP_PATHS:
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            raise
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            client_ip  = (request.client.host if request.client else "unknown")

            logger.info(
                "http_request",
                method=request.method,
                path=request.url.path,
                status=status_code,
                latency_ms=round(elapsed_ms, 1),
                ip=client_ip,
                user_agent=request.headers.get("user-agent", "")[:100],
            )


class MetricsMiddleware(BaseHTTPMiddleware):
    """Record Prometheus request metrics."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if not metrics_enabled():
            return await call_next(request)

        start  = time.perf_counter()
        method = request.method
        path   = request.url.path

        # Normalize dynamic paths to avoid cardinality explosion
        if "/portfolio/build" in path:
            path = "/portfolio/build"
        elif "/llm/" in path:
            path = "/llm/ops"

        response = await call_next(request)

        duration = time.perf_counter() - start
        HTTP_REQUESTS_TOTAL.labels(
            method=method, path=path, status=str(response.status_code)
        ).inc()
        HTTP_REQUEST_DURATION.labels(method=method, path=path).observe(duration)

        return response

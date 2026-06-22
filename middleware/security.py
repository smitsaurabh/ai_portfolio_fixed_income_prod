"""
Security middleware.

1. API key authentication (X-API-Key header)
2. Security headers (CSP, HSTS, X-Frame-Options, etc.)
3. Request ID injection for distributed tracing
"""
from __future__ import annotations

import uuid

import structlog
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from india_fixed_income.core.settings import get_settings

logger = structlog.get_logger(__name__)

# Paths exempt from API key checks
_PUBLIC_PATHS = {"/", "/health", "/docs", "/redoc", "/openapi.json", "/metrics", "/static"}


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Inject a unique request ID into every request and response."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class APIKeyMiddleware(BaseHTTPMiddleware):
    """
    Validate X-API-Key header against configured keys.
    Skips public paths and when REQUIRE_API_KEY is False.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()

        if not settings.REQUIRE_API_KEY:
            return await call_next(request)

        path = request.url.path
        if any(path == p or path.startswith("/static") for p in _PUBLIC_PATHS):
            return await call_next(request)

        api_key = request.headers.get(settings.API_KEY_HEADER, "")
        if not api_key or api_key not in settings.API_KEYS:
            logger.warning("invalid_api_key", path=path, ip=request.client.host if request.client else "unknown")
            return JSONResponse(
                status_code=401,
                content={"error": "AUTHENTICATION_REQUIRED", "message": "Valid API key required"},
            )

        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Inject security headers into every response."""

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        response = await call_next(request)

        if not settings.ENABLE_SECURITY_HEADERS:
            return response

        response.headers["X-Content-Type-Options"]    = "nosniff"
        response.headers["X-Frame-Options"]            = "DENY"
        response.headers["X-XSS-Protection"]          = "1; mode=block"
        response.headers["Referrer-Policy"]            = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"]         = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"]    = settings.CONTENT_SECURITY_POLICY

        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response

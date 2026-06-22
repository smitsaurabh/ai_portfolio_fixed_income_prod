"""
Production FastAPI application factory.
"""
from __future__ import annotations

import sentry_sdk
import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import make_asgi_app
from sentry_sdk.integrations.asgi import SentryAsgiMiddleware

from india_fixed_income.core import configure_logging, get_logger, get_settings
from india_fixed_income.core.exceptions import AppException
from india_fixed_income.middleware.security import (
    APIKeyMiddleware, RequestIDMiddleware, SecurityHeadersMiddleware,
)
from india_fixed_income.middleware.observability import LoggingMiddleware, MetricsMiddleware
from india_fixed_income.routers import llm_router, portfolio_router
from india_fixed_income.services import get_portfolio_service

configure_logging()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    if settings.sentry_configured:
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.ENVIRONMENT.value,
            release=settings.APP_VERSION,
            traces_sample_rate=0.1,
        )

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Production-grade AI-powered fixed income portfolio builder "
            "for the India debt market. Supports local LLMs (Ollama) and "
            "cloud providers (Anthropic Claude, OpenAI)."
        ),
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(MetricsMiddleware)
    app.add_middleware(APIKeyMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    if settings.sentry_configured:
        app.add_middleware(SentryAsgiMiddleware)

    if settings.METRICS_ENABLED:
        app.mount(settings.METRICS_PATH, make_asgi_app())

    if settings.UI_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(settings.UI_DIR)), name="static")

    app.include_router(portfolio_router)
    app.include_router(llm_router)

    @app.on_event("startup")
    async def startup() -> None:
        logger.info("app_startup", env=settings.ENVIRONMENT.value, version=settings.APP_VERSION)
        get_portfolio_service()

    @app.on_event("shutdown")
    async def shutdown() -> None:
        logger.info("app_shutdown")

    @app.get("/health", tags=["System"])
    async def health():
        cfg = get_portfolio_service().llm_cfg
        return {
            "status": "ok",
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT.value,
            "instrument_count": 40,
            "active_llm_provider": cfg.provider.value,
            "active_llm_model": (
                cfg.ollama_model if cfg.provider.value == "ollama"
                else cfg.anthropic_model if cfg.provider.value == "anthropic"
                else cfg.openai_model
            ),
        }

    @app.get("/", include_in_schema=False)
    async def dashboard():
        index = settings.UI_DIR / "index.html"
        if not index.exists():
            return JSONResponse(status_code=404, content={"detail": "UI not found"})
        return FileResponse(str(index), media_type="text/html")

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        logger.warning("app_exception", error_code=exc.error_code, message=exc.message)
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("unhandled_exception", error=str(exc))
        return JSONResponse(
            status_code=500,
            content={"error": "INTERNAL_ERROR", "message": "An unexpected error occurred."},
        )

    return app


app = create_app()

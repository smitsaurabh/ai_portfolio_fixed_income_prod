"""
Portfolio service — orchestrates engine + LLM, adds caching,
metrics recording, retry logic, and audit logging.
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Optional

import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from india_fixed_income.analytics import LLMConfig, generate_ai_analysis
from india_fixed_income.core.exceptions import LLMError, PortfolioError
from india_fixed_income.core.settings import get_settings
from india_fixed_income.engine import PortfolioEngine
from india_fixed_income.models import PortfolioRequest, PortfolioResponse
from india_fixed_income.monitoring.metrics import (
    LLM_ACTIVE_PROVIDER,
    LLM_REQUEST_DURATION,
    LLM_REQUESTS_TOTAL,
    PORTFOLIO_AMOUNT_HISTOGRAM,
    PORTFOLIO_BUILD_DURATION,
    PORTFOLIO_BUILDS_TOTAL,
    PORTFOLIO_YIELD_HISTOGRAM,
    metrics_enabled,
)

logger = structlog.get_logger(__name__)

# In-memory cache (replace with Redis in production via REDIS_URL)
_cache: dict[str, tuple[PortfolioResponse, float]] = {}


def _cache_key(req: PortfolioRequest) -> str:
    """Deterministic cache key from request fields."""
    payload = json.dumps(req.model_dump(), sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()[:32]


def _get_cached(key: str) -> Optional[PortfolioResponse]:
    settings = get_settings()
    if key in _cache:
        resp, ts = _cache[key]
        if time.time() - ts < settings.CACHE_TTL_SECONDS:
            return resp
        del _cache[key]
    return None


def _set_cached(key: str, resp: PortfolioResponse) -> None:
    _cache[key] = (resp, time.time())


class PortfolioService:
    """
    High-level portfolio service used by API routers.

    Responsibilities:
    - Build portfolios via PortfolioEngine
    - Cache results (memory / Redis)
    - Record Prometheus metrics
    - Coordinate LLM analysis with retry + fallback
    - Emit structured audit logs
    """

    def __init__(self, llm_cfg: Optional[LLMConfig] = None) -> None:
        self._engine   = PortfolioEngine()
        self._llm_cfg  = llm_cfg or LLMConfig()
        self._settings = get_settings()
        logger.info("portfolio_service_init", llm_provider=self._llm_cfg.provider.value)

    # ── Portfolio construction ───────────────────────────────────────────────

    def build(self, req: PortfolioRequest) -> PortfolioResponse:
        """Build portfolio — cached, metered, audited."""
        key    = _cache_key(req)
        cached = _get_cached(key)
        if cached:
            logger.debug("portfolio_cache_hit", key=key[:8])
            return cached

        t0 = time.perf_counter()
        try:
            resp = self._engine.build(req)
        except Exception as e:
            logger.error("portfolio_build_failed", error=str(e), profile=req.risk_profile.value)
            raise PortfolioError(f"Portfolio construction failed: {e}")

        elapsed = time.perf_counter() - t0
        _set_cached(key, resp)

        # Metrics
        if metrics_enabled():
            PORTFOLIO_BUILDS_TOTAL.labels(
                risk_profile=req.risk_profile.value,
                investor_type=req.investor_type.value,
                with_ai="false",
            ).inc()
            PORTFOLIO_BUILD_DURATION.labels(risk_profile=req.risk_profile.value).observe(elapsed)
            PORTFOLIO_YIELD_HISTOGRAM.observe(resp.metrics.weighted_yield_pct)
            PORTFOLIO_AMOUNT_HISTOGRAM.observe(req.investment_amount_inr)

        logger.info(
            "portfolio_built",
            profile=req.risk_profile.value,
            amount=req.investment_amount_inr,
            yield_pct=resp.metrics.weighted_yield_pct,
            instruments=resp.metrics.number_of_instruments,
            elapsed_ms=round(elapsed * 1000, 1),
            cached=False,
        )
        return resp

    # ── LLM analysis ────────────────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(LLMError),
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def analyse(self, resp: PortfolioResponse) -> str:
        """Run LLM analysis with retry on transient failures."""
        provider = self._llm_cfg.provider.value
        model    = self._llm_cfg.ollama_model  # will differ per provider
        t0 = time.perf_counter()

        try:
            analysis = generate_ai_analysis(resp, self._llm_cfg)
            elapsed  = time.perf_counter() - t0

            if metrics_enabled():
                LLM_REQUESTS_TOTAL.labels(provider=provider, model=model, status="success").inc()
                LLM_REQUEST_DURATION.labels(provider=provider, model=model).observe(elapsed)

            logger.info(
                "llm_analysis_complete",
                provider=provider,
                elapsed_ms=round(elapsed * 1000, 1),
                chars=len(analysis),
            )
            return analysis

        except RuntimeError as e:
            elapsed = time.perf_counter() - t0
            if metrics_enabled():
                LLM_REQUESTS_TOTAL.labels(provider=provider, model=model, status="error").inc()
            logger.warning("llm_analysis_failed", provider=provider, error=str(e), elapsed_ms=round(elapsed*1000,1))
            raise LLMError(str(e))

    def build_with_ai(self, req: PortfolioRequest) -> PortfolioResponse:
        """Build portfolio and run LLM analysis."""
        resp = self.build(req)
        try:
            resp.ai_analysis = self.analyse(resp)
        except LLMError as e:
            logger.warning("llm_unavailable_graceful_degradation", error=str(e))
            resp.ai_analysis = (
                f"AI analysis temporarily unavailable ({e.message}). "
                "Ensure your LLM provider is configured and reachable."
            )
        if metrics_enabled():
            PORTFOLIO_BUILDS_TOTAL.labels(
                risk_profile=req.risk_profile.value,
                investor_type=req.investor_type.value,
                with_ai="true",
            ).inc()
        return resp

    # ── LLM config management ────────────────────────────────────────────────

    def switch_llm(self, new_cfg: LLMConfig) -> None:
        """Hot-swap LLM configuration."""
        old = self._llm_cfg.provider.value
        self._llm_cfg = new_cfg
        new = new_cfg.provider.value
        if metrics_enabled():
            LLM_ACTIVE_PROVIDER.labels(provider=new, model=new_cfg.ollama_model).set(1)
        logger.info("llm_switched", from_provider=old, to_provider=new)

    @property
    def llm_cfg(self) -> LLMConfig:
        return self._llm_cfg


# ── Singleton ─────────────────────────────────────────────────────────────────
_service: Optional[PortfolioService] = None


def get_portfolio_service() -> PortfolioService:
    """FastAPI dependency — returns singleton PortfolioService."""
    global _service
    if _service is None:
        _service = PortfolioService()
    return _service

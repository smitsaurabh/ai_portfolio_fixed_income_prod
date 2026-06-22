"""
Prometheus metrics — defined once, imported everywhere.
"""
from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, REGISTRY

from india_fixed_income.core.settings import get_settings

# ── HTTP metrics ──────────────────────────────────────────────────────────────
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "path"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

# ── Portfolio metrics ─────────────────────────────────────────────────────────
PORTFOLIO_BUILDS_TOTAL = Counter(
    "portfolio_builds_total",
    "Total portfolio builds",
    ["risk_profile", "investor_type", "with_ai"],
)

PORTFOLIO_BUILD_DURATION = Histogram(
    "portfolio_build_duration_seconds",
    "Portfolio build latency",
    ["risk_profile"],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5],
)

# ── LLM metrics ───────────────────────────────────────────────────────────────
LLM_REQUESTS_TOTAL = Counter(
    "llm_requests_total",
    "Total LLM analysis requests",
    ["provider", "model", "status"],
)

LLM_REQUEST_DURATION = Histogram(
    "llm_request_duration_seconds",
    "LLM request latency",
    ["provider", "model"],
    buckets=[1, 5, 10, 30, 60, 120, 300],
)

LLM_ACTIVE_PROVIDER = Gauge(
    "llm_active_provider_info",
    "Currently active LLM provider (label only)",
    ["provider", "model"],
)

# ── Business metrics ──────────────────────────────────────────────────────────
PORTFOLIO_YIELD_HISTOGRAM = Histogram(
    "portfolio_yield_pct",
    "Distribution of portfolio weighted yields",
    buckets=[5.0, 6.0, 7.0, 7.5, 8.0, 8.5, 9.0, 10.0, 12.0, 15.0],
)

PORTFOLIO_AMOUNT_HISTOGRAM = Histogram(
    "portfolio_amount_inr",
    "Distribution of portfolio investment amounts",
    buckets=[100_000, 500_000, 1_000_000, 5_000_000, 10_000_000, 50_000_000],
)


def metrics_enabled() -> bool:
    return get_settings().METRICS_ENABLED

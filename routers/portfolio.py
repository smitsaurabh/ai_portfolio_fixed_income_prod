"""Portfolio API router — /portfolio/* endpoints."""
from __future__ import annotations

import time

import structlog
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from india_fixed_income.models import AssetCategory, PortfolioRequest, PortfolioResponse
from india_fixed_income.config import PROFILE_TEMPLATES
from india_fixed_income.config.universe import ALL_INSTRUMENTS
from india_fixed_income.services import PortfolioService, get_portfolio_service
from india_fixed_income.routers.schemas import (
    InstrumentSummary,
    ProfileSummary,
    PortfolioResponseEnvelope,
)

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/portfolio", tags=["Portfolio"])


@router.get("/profiles", response_model=list[ProfileSummary])
async def list_profiles():
    """Return metadata for all five risk profiles with Hindi names."""
    return [
        ProfileSummary(
            profile=rp.value,
            label_english=meta.label_english,
            label_hindi=meta.label_hindi,
            max_drawdown_pct=meta.max_drawdown_pct,
            instrument_count=len(meta.base_allocations),
        )
        for rp, meta in PROFILE_TEMPLATES.items()
    ]


@router.get("/instruments", response_model=list[InstrumentSummary])
async def list_instruments(
    category:     AssetCategory | None = Query(None, description="Filter by asset class"),
    min_yield:    float | None = Query(None, ge=0, le=30, description="Minimum yield %"),
    nri_eligible: bool  | None = Query(None, description="NRI-eligible instruments only"),
    liquidity:    str   | None = Query(None, description="High / Medium / Low"),
):
    """List full India debt market instrument universe with optional filters."""
    results = ALL_INSTRUMENTS
    if category     is not None: results = [i for i in results if i.category == category]
    if min_yield    is not None: results = [i for i in results if i.indicative_yield >= min_yield]
    if nri_eligible is not None: results = [i for i in results if i.nri_eligible == nri_eligible]
    if liquidity    is not None: results = [i for i in results if i.liquidity.lower() == liquidity.lower()]

    return [
        InstrumentSummary(
            isin_prefix=i.isin_prefix, name=i.name,
            category=i.category.value, indicative_yield=i.indicative_yield,
            modified_duration=i.modified_duration, credit_rating=i.credit_rating,
            min_investment=i.min_investment, liquidity=i.liquidity, nri_eligible=i.nri_eligible,
        )
        for i in results
    ]


@router.post("/build", response_model=PortfolioResponse)
async def build_portfolio(
    req:     PortfolioRequest,
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    Build a fixed income portfolio without AI analysis.
    Responses are cached for 5 minutes (configurable via CACHE_TTL_SECONDS).
    """
    return service.build(req)


@router.post("/build-with-ai", response_model=PortfolioResponse)
async def build_portfolio_with_ai(
    req:     PortfolioRequest,
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    Build portfolio + AI narrative analysis via the active LLM provider.

    - Local (Ollama): zero cost, data stays on-device
    - Cloud (Anthropic / OpenAI): requires API key in environment
    - Graceful degradation: if LLM fails, portfolio is still returned

    Average latency:
    - Without AI: < 50ms
    - With Ollama (7B model): 5–20s
    - With Ollama (14B model): 10–40s
    - With Anthropic API: 3–8s
    """
    return service.build_with_ai(req)

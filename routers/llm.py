"""LLM management router — /llm/* endpoints."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from india_fixed_income.analytics import (
    RECOMMENDED_OLLAMA_MODELS,
    LLMConfig,
    LLMProvider,
    get_ollama_status,
)
from india_fixed_income.core.settings import get_settings
from india_fixed_income.services import PortfolioService, get_portfolio_service

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/llm", tags=["LLM"])


class LLMSwitchRequest(BaseModel):
    provider:        str           = Field(..., description="ollama | anthropic | openai")
    model:           str | None    = Field(None, description="Model name override")
    ollama_base_url: str | None    = Field(None, description="Ollama base URL override")
    openai_base_url: str | None    = Field(None, description="OpenAI-compat base URL (LM Studio)")


class LLMSwitchResponse(BaseModel):
    provider: str
    model:    str
    message:  str


@router.get("/status")
async def llm_status(service: PortfolioService = Depends(get_portfolio_service)):
    """
    Return LLM provider status:
    - Ollama running state and pulled models
    - API key presence for cloud providers
    - Active provider and model
    - Recommendations for this task
    """
    cfg      = service.llm_cfg
    settings = get_settings()
    status   = get_ollama_status(cfg.ollama_base_url)

    status.update({
        "active_provider":    cfg.provider.value,
        "active_model": (
            cfg.ollama_model    if cfg.provider == LLMProvider.OLLAMA
            else cfg.anthropic_model if cfg.provider == LLMProvider.ANTHROPIC
            else cfg.openai_model
        ),
        "fallback_enabled":   cfg.fallback_to_next_provider,
        "env_anthropic_set":  bool(settings.ANTHROPIC_API_KEY),
        "env_openai_set":     bool(settings.OPENAI_API_KEY),
    })
    return status


@router.get("/models")
async def llm_models():
    """Return curated model recommendations for India fixed income analysis."""
    return {
        "recommended": RECOMMENDED_OLLAMA_MODELS,
        "install_note": (
            "Install Ollama: https://ollama.com/download. "
            "Pull a model: ollama pull deepseek-r1:14b. "
            "Then switch via POST /llm/switch."
        ),
    }


@router.post("/switch", response_model=LLMSwitchResponse)
async def llm_switch(
    req:     LLMSwitchRequest,
    service: PortfolioService = Depends(get_portfolio_service),
):
    """
    Hot-swap the active LLM provider and model without restarting the server.
    All subsequent /portfolio/build-with-ai requests will use the new provider.
    """
    try:
        provider = LLMProvider(req.provider)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid provider '{req.provider}'. Valid values: ollama, anthropic, openai",
        )

    old_cfg = service.llm_cfg
    new_cfg = LLMConfig(
        provider=provider,
        ollama_base_url=req.ollama_base_url or old_cfg.ollama_base_url,
        ollama_model=(
            req.model if provider == LLMProvider.OLLAMA and req.model
            else old_cfg.ollama_model
        ),
        anthropic_api_key=old_cfg.anthropic_api_key,
        anthropic_model=(
            req.model if provider == LLMProvider.ANTHROPIC and req.model
            else old_cfg.anthropic_model
        ),
        openai_api_key=old_cfg.openai_api_key,
        openai_base_url=req.openai_base_url or old_cfg.openai_base_url,
        openai_model=(
            req.model if provider == LLMProvider.OPENAI and req.model
            else old_cfg.openai_model
        ),
        fallback_to_next_provider=old_cfg.fallback_to_next_provider,
    )
    service.switch_llm(new_cfg)

    active_model = (
        new_cfg.ollama_model    if provider == LLMProvider.OLLAMA
        else new_cfg.anthropic_model if provider == LLMProvider.ANTHROPIC
        else new_cfg.openai_model
    )
    return LLMSwitchResponse(
        provider=provider.value,
        model=active_model,
        message=f"Switched to {provider.value} / {active_model}",
    )

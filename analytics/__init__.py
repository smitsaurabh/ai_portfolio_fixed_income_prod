"""
AI Analysis Module — Multi-Provider LLM Layer
==============================================
Supports three provider backends, tried in priority order:

  1. Ollama  (local, private, zero API cost)
     Best models for India fixed income analysis:
       • deepseek-r1:14b   — best reasoning + math, chain-of-thought
       • qwen2.5:14b       — strong multilingual, financial reasoning
       • mistral:7b        — fast, good instruction following, low VRAM
       • llama3.1:8b       — solid all-rounder, wide community support
       • phi4-mini         — best quality under 4 GB RAM

  2. Anthropic Claude  (cloud, highest accuracy)
       • claude-opus-4-6   — frontier financial reasoning

  3. OpenAI-compatible  (any OpenAI-spec endpoint, e.g. LM Studio, vLLM)

Provider selection is controlled via environment variables or the
LLMConfig dataclass passed to generate_ai_analysis().

Environment variables
---------------------
  LLM_PROVIDER          = ollama | anthropic | openai  (default: ollama)
  OLLAMA_BASE_URL       = http://localhost:11434       (default)
  OLLAMA_MODEL          = deepseek-r1:14b              (default)
  ANTHROPIC_API_KEY     = sk-ant-...
  OPENAI_API_KEY        = sk-...
  OPENAI_BASE_URL       = https://api.openai.com/v1    (or LM Studio URL)
  OPENAI_MODEL          = gpt-4o
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import httpx

from india_fixed_income.models import PortfolioResponse

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Model recommendations for financial portfolio analysis
# ---------------------------------------------------------------------------

class LLMProvider(str, Enum):
    OLLAMA     = "ollama"
    ANTHROPIC  = "anthropic"
    OPENAI     = "openai"       # also covers LM Studio, vLLM, Groq, etc.


# Curated model list for Ollama — ordered by recommendation for this task
RECOMMENDED_OLLAMA_MODELS = [
    {
        "model":       "deepseek-r1:14b",
        "pull_cmd":    "ollama pull deepseek-r1:14b",
        "vram_gb":     9,
        "why":         "Best chain-of-thought reasoning + math; great for multi-step portfolio logic",
        "speed":       "medium",
        "context_k":   32,
    },
    {
        "model":       "qwen2.5:14b",
        "pull_cmd":    "ollama pull qwen2.5:14b",
        "vram_gb":     9,
        "why":         "Strong financial & multilingual reasoning; excellent instruction following",
        "speed":       "medium",
        "context_k":   128,
    },
    {
        "model":       "mistral:7b",
        "pull_cmd":    "ollama pull mistral:7b",
        "vram_gb":     5,
        "why":         "Fast responses; good structured-output discipline; low VRAM footprint",
        "speed":       "fast",
        "context_k":   32,
    },
    {
        "model":       "llama3.1:8b",
        "pull_cmd":    "ollama pull llama3.1:8b",
        "vram_gb":     5,
        "why":         "Well-rounded; best community support; solid financial reasoning",
        "speed":       "fast",
        "context_k":   128,
    },
    {
        "model":       "phi4-mini",
        "pull_cmd":    "ollama pull phi4-mini",
        "vram_gb":     3,
        "why":         "Best quality under 4 GB RAM; good math; runs on CPU-only machines",
        "speed":       "fast",
        "context_k":   16,
    },
]


# ---------------------------------------------------------------------------
# Configuration dataclass
# ---------------------------------------------------------------------------

@dataclass
class LLMConfig:
    """Runtime configuration for the LLM analysis layer."""

    provider: LLMProvider = field(
        default_factory=lambda: LLMProvider(os.environ.get("LLM_PROVIDER", "ollama"))
    )

    # Ollama
    ollama_base_url: str = field(
        default_factory=lambda: os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    ollama_model: str = field(
        default_factory=lambda: os.environ.get("OLLAMA_MODEL", "deepseek-r1:14b")
    )

    # Anthropic
    anthropic_api_key: Optional[str] = field(
        default_factory=lambda: os.environ.get("ANTHROPIC_API_KEY")
    )
    anthropic_model: str = field(
        default_factory=lambda: os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-6")
    )

    # OpenAI-compatible
    openai_api_key: Optional[str] = field(
        default_factory=lambda: os.environ.get("OPENAI_API_KEY")
    )
    openai_base_url: str = field(
        default_factory=lambda: os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    )
    openai_model: str = field(
        default_factory=lambda: os.environ.get("OPENAI_MODEL", "gpt-4o")
    )

    # Common
    max_tokens: int = 700
    temperature: float = 0.3          # low temp for factual financial analysis
    timeout_seconds: int = 120        # local models can be slow on CPU
    fallback_to_next_provider: bool = True


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
You are a senior fixed income portfolio strategist with deep expertise in the India debt market.
You have 20+ years of experience advising institutional and retail clients on RBI policy,
SEBI regulations, G-Sec / SDL dynamics, corporate bond credit analysis, and FEMA/tax rules
for NRI investors.

When analysing a portfolio you:
- Reference specific India market context (RBI repo rate, 10-year G-Sec benchmark, SEBI regulations)
- Distinguish correctly between G-Sec / SDL / PSU bonds and corporate credit risk
- Explain tax treatment nuances (post Apr 2023 Debt MF regime, SGB exemption, InvIT distributions)
- Flag liquidity and concentration risks specific to the Indian bond market
- Provide concise, actionable insights — no generic boilerplate

Respond in plain professional English. No markdown headers or bold text.
Use numbered points only when listing multiple items. Maximum 300 words.
"""


# ---------------------------------------------------------------------------
# Portfolio summary builder (shared across all providers)
# ---------------------------------------------------------------------------

def _build_prompt(resp: PortfolioResponse) -> str:
    req  = resp.request
    m    = resp.metrics

    holdings_text = "\n".join(
        f"  {h.instrument.name} | {h.weight_pct:.1f}% | "
        f"yield {h.instrument.indicative_yield:.2f}% | "
        f"dur {h.instrument.modified_duration:.1f}y | "
        f"rating {h.instrument.credit_rating} | "
        f"tax: {h.instrument.tax_treatment.value}"
        for h in resp.holdings
    )
    bucket_text = " | ".join(f"{k}: {v:.0f}%" for k, v in m.maturity_bucket_distribution.items() if v > 0)
    cat_text    = " | ".join(f"{k}: {v:.0f}%" for k, v in m.category_distribution.items() if v > 0)

    return f"""Portfolio for AI Analysis
=========================
Investor profile  : {resp.profile_label} ({resp.profile_label_hindi})
Investment amount : Rs {req.investment_amount_inr:,.0f}
Horizon           : {req.horizon.value}
RBI rate view     : {req.rbi_rate_view.value}
Tax bracket       : {req.tax_bracket.value}
Investor type     : {req.investor_type.value}
ESG preference    : {'Yes' if req.esg_preference else 'No'}

Portfolio metrics
-----------------
Weighted yield    : {m.weighted_yield_pct:.2f}%
Annual income est.: Rs {m.annual_income_inr:,.0f}
Avg duration      : {m.weighted_duration_years:.1f} years
Max drawdown est. : ~{m.estimated_max_drawdown_pct:.1f}%
Instruments       : {m.number_of_instruments}

Maturity profile  : {bucket_text}
Asset categories  : {cat_text}

Holdings (name | weight | yield | duration | rating | tax)
-----------------------------------------------------------
{holdings_text}

System warnings
---------------
{chr(10).join(resp.warnings) if resp.warnings else 'None'}

Please provide:
1. Overall suitability (2 sentences): how well does this portfolio fit the risk profile and horizon?
2. Two portfolio strengths specific to the India debt market.
3. Two key risks to monitor over the next 6-12 months.
4. One tactical suggestion given the stated RBI rate view and tax bracket.
"""


# ---------------------------------------------------------------------------
# Provider backends
# ---------------------------------------------------------------------------

def _call_ollama(prompt: str, cfg: LLMConfig) -> str:
    """
    Call a locally running Ollama instance via its REST API.
    Uses the /api/chat endpoint (Ollama >= 0.1.14).
    """
    url = f"{cfg.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model":   cfg.ollama_model,
        "stream":  False,
        "options": {
            "temperature": cfg.temperature,
            "num_predict": cfg.max_tokens,
        },
        "messages": [
            {"role": "system",  "content": _SYSTEM_PROMPT},
            {"role": "user",    "content": prompt},
        ],
    }

    logger.info("Calling Ollama model=%s at %s", cfg.ollama_model, url)
    t0 = time.perf_counter()

    with httpx.Client(timeout=cfg.timeout_seconds) as client:
        # First check Ollama is running
        try:
            client.get(f"{cfg.ollama_base_url.rstrip('/')}/api/tags", timeout=5)
        except httpx.ConnectError:
            raise RuntimeError(
                f"Ollama is not running at {cfg.ollama_base_url}. "
                "Start it with: ollama serve"
            )

        resp = client.post(url, json=payload)
        resp.raise_for_status()

    elapsed = time.perf_counter() - t0
    data = resp.json()
    text = data.get("message", {}).get("content", "")
    logger.info("Ollama responded in %.1fs (%d chars)", elapsed, len(text))

    if not text:
        raise ValueError("Ollama returned empty content")
    return text.strip()


def _call_anthropic(prompt: str, cfg: LLMConfig) -> str:
    """Call the Anthropic Claude API."""
    try:
        import anthropic
    except ImportError:
        raise ImportError("pip install anthropic")

    key = cfg.anthropic_api_key
    if not key:
        raise ValueError("ANTHROPIC_API_KEY not set")

    client = anthropic.Anthropic(api_key=key)
    logger.info("Calling Anthropic model=%s", cfg.anthropic_model)
    t0 = time.perf_counter()

    message = client.messages.create(
        model=cfg.anthropic_model,
        max_tokens=cfg.max_tokens,
        temperature=cfg.temperature,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    elapsed = time.perf_counter() - t0
    text = message.content[0].text if message.content else ""
    logger.info("Anthropic responded in %.1fs (%d chars)", elapsed, len(text))
    return text.strip()


def _call_openai_compat(prompt: str, cfg: LLMConfig) -> str:
    """
    Call any OpenAI-compatible endpoint.
    Works with: OpenAI, LM Studio, vLLM, Groq, Together AI, Anyscale, etc.
    """
    url = f"{cfg.openai_base_url.rstrip('/')}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if cfg.openai_api_key:
        headers["Authorization"] = f"Bearer {cfg.openai_api_key}"

    payload = {
        "model": cfg.openai_model,
        "max_tokens": cfg.max_tokens,
        "temperature": cfg.temperature,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
    }

    logger.info("Calling OpenAI-compat model=%s at %s", cfg.openai_model, url)
    t0 = time.perf_counter()

    with httpx.Client(timeout=cfg.timeout_seconds) as client:
        resp = client.post(url, json=payload, headers=headers)
        resp.raise_for_status()

    elapsed = time.perf_counter() - t0
    data = resp.json()
    text = data["choices"][0]["message"]["content"]
    logger.info("OpenAI-compat responded in %.1fs (%d chars)", elapsed, len(text))
    return text.strip()


# ---------------------------------------------------------------------------
# Ollama utilities
# ---------------------------------------------------------------------------

def list_ollama_models(base_url: str = "http://localhost:11434") -> list[dict]:
    """Return list of models currently pulled in Ollama."""
    try:
        with httpx.Client(timeout=5) as client:
            r = client.get(f"{base_url.rstrip('/')}/api/tags")
            r.raise_for_status()
            return r.json().get("models", [])
    except Exception as e:
        logger.warning("Could not list Ollama models: %s", e)
        return []


def check_ollama_running(base_url: str = "http://localhost:11434") -> bool:
    """Return True if Ollama is reachable."""
    try:
        with httpx.Client(timeout=3) as client:
            client.get(f"{base_url.rstrip('/')}/api/tags")
            return True
    except Exception:
        return False


def get_ollama_status(base_url: str = "http://localhost:11434") -> dict:
    """Return a status dict for the /llm/status API endpoint."""
    running = check_ollama_running(base_url)
    models  = list_ollama_models(base_url) if running else []
    pulled  = [m["name"] for m in models]

    recommendations = []
    for rec in RECOMMENDED_OLLAMA_MODELS:
        recommendations.append({
            **rec,
            "available": any(rec["model"] in p for p in pulled),
        })

    return {
        "ollama_running":     running,
        "ollama_url":         base_url,
        "pulled_models":      pulled,
        "recommendations":    recommendations,
        "env_provider":       os.environ.get("LLM_PROVIDER", "ollama"),
        "env_ollama_model":   os.environ.get("OLLAMA_MODEL", "deepseek-r1:14b"),
        "env_anthropic_set":  bool(os.environ.get("ANTHROPIC_API_KEY")),
        "env_openai_set":     bool(os.environ.get("OPENAI_API_KEY")),
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

_PROVIDER_ORDER = {
    LLMProvider.OLLAMA:    (_call_ollama,         "Ollama"),
    LLMProvider.ANTHROPIC: (_call_anthropic,      "Anthropic"),
    LLMProvider.OPENAI:    (_call_openai_compat,  "OpenAI-compat"),
}


def generate_ai_analysis(
    resp: PortfolioResponse,
    cfg:  LLMConfig | None = None,
) -> str:
    """
    Generate an India fixed income portfolio analysis using the configured LLM.

    Provider priority:
      - Uses cfg.provider (or LLM_PROVIDER env var, default: ollama)
      - If that fails and cfg.fallback_to_next_provider is True, tries remaining providers
        in order: ollama → anthropic → openai

    Returns the analysis text string.
    """
    if cfg is None:
        cfg = LLMConfig()

    prompt = _build_prompt(resp)

    # Build ordered provider list starting from configured primary
    all_providers = list(LLMProvider)
    # Put the configured provider first
    ordered = [cfg.provider] + [p for p in all_providers if p != cfg.provider]

    last_error: Exception | None = None

    for provider in ordered:
        fn, label = _PROVIDER_ORDER[provider]
        try:
            logger.info("Attempting analysis with provider: %s", label)
            result = fn(prompt, cfg)
            logger.info("Analysis succeeded via %s", label)
            return f"[{label}] {result}"
        except Exception as e:
            logger.warning("Provider %s failed: %s", label, e)
            last_error = e
            if not cfg.fallback_to_next_provider:
                break
            # Only try next provider if relevant credential/service exists
            continue

    raise RuntimeError(
        f"All LLM providers failed. Last error: {last_error}. "
        "Ensure Ollama is running (ollama serve) or set ANTHROPIC_API_KEY / OPENAI_API_KEY."
    )


# ---------------------------------------------------------------------------
# Legacy shim — keeps existing call sites working unchanged
# ---------------------------------------------------------------------------

def generate_ai_analysis_claude(
    resp:    PortfolioResponse,
    api_key: str | None = None,
    model:   str = "claude-opus-4-6",
) -> str:
    """Backward-compatible wrapper that forces Anthropic provider."""
    cfg = LLMConfig(
        provider=LLMProvider.ANTHROPIC,
        anthropic_api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"),
        anthropic_model=model,
        fallback_to_next_provider=False,
    )
    return generate_ai_analysis(resp, cfg)

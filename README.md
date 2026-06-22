# India Fixed Income Portfolio Builder

A production-grade, AI-powered Python platform for constructing fixed income portfolios across the full India debt market. Covers G-Secs, T-Bills, SDLs, PSU bonds, NCDs, Debt MFs, Bank FDs, Small Savings, Sovereign Gold Bonds, InvITs, REITs, AT1/Tier-2 bonds, and MLDs — with a 5-stage overlay engine, multi-provider LLM analysis (local Ollama or cloud), a single-page dashboard UI, and a production stack including Nginx, Redis, Prometheus, Grafana, and Kubernetes.

---

## Table of contents

- [Features](#features)
- [What's new in v2 (production release)](#whats-new-in-v2)
- [Asset universe](#asset-universe)
- [Risk profiles](#risk-profiles)
- [Architecture](#architecture)
- [Quick start — local development](#quick-start--local-development)
- [Generating your .env file](#generating-your-env-file)
- [Local LLM setup with Ollama](#local-llm-setup-with-ollama)
- [REST API reference](#rest-api-reference)
- [Dashboard UI](#dashboard-ui)
- [Running tests](#running-tests)
- [Portfolio construction logic](#portfolio-construction-logic)
- [LLM providers](#llm-providers)
- [Tax framework](#tax-framework)
- [Production deployment](#production-deployment)
- [Environment variables reference](#environment-variables-reference)
- [Monitoring and observability](#monitoring-and-observability)
- [Security](#security)
- [Live yield feed integration](#live-yield-feed-integration)
- [Disclaimers](#disclaimers)

---

## Features

- **40-instrument universe** across 12 India debt market asset classes with real ISINs
- **Five risk profiles** — Conservative (Rakshak) to Aggressive (Utsahi) with Hindi names
- **Five-stage overlay pipeline** — RBI rate view → horizon → tax bracket → investor type (NRI/FEMA) → ESG
- **Multi-provider LLM** — local Ollama (DeepSeek-R1, Qwen2.5, Mistral, Llama3) with automatic cloud fallback (Anthropic Claude, OpenAI-compatible)
- **Single-page dashboard UI** — allocation charts, holdings table, maturity ladder, tax impact tab, AI analysis panel, live LLM switcher
- **Production FastAPI** — structured JSON logging (structlog), Prometheus metrics, Sentry error tracking, API key auth, security headers, request ID tracing
- **Gunicorn + Uvicorn** workers — multi-process for real concurrency
- **Docker Compose stack** — API + Nginx (TLS) + Redis (cache) + Ollama (LLM) + Prometheus + Grafana
- **Kubernetes manifests** — Deployment, Service, HPA (2–10 pods), Ingress, non-root security context
- **30 tests** — models, engine invariants, overlay combinations, API contracts
- **Pydantic v2** strict validation throughout
- **One-command `.env` generator** — all secrets generated with `secrets.token_hex`

---

## What's new in v2

| Area | v1 | v2 (production) |
|---|---|---|
| LLM | Anthropic Claude only | Ollama (local) + Claude + OpenAI-compat + auto-fallback |
| Logging | `print` / stdlib | structlog — JSON in prod, pretty in dev |
| Config | Hardcoded / basic env | `pydantic-settings` — validated at startup, fails fast |
| Auth | None | API key middleware (`X-API-Key` header) |
| Metrics | None | Prometheus counters + histograms (HTTP, portfolio, LLM) |
| Error handling | Generic 500 | Typed exception hierarchy (PortfolioError, LLMError, etc.) |
| Resilience | None | `tenacity` retry + graceful degradation on LLM failure |
| Caching | None | In-memory (TTL) + Redis slot for horizontal scale |
| Process model | Single uvicorn | Gunicorn managing multiple uvicorn workers |
| Deployment | Manual | Docker Compose full stack + Kubernetes manifests |
| Security | CORS only | API key auth + CSP/HSTS/X-Frame headers + non-root Docker |
| Secret management | None | `scripts/generate_env.py` one-command generator |

---

## Asset universe

| Category | Key instruments | Notes |
|---|---|---|
| G-Sec / T-Bill | T-Bills (91/182/364-day), Dated G-Sec (2/5/10/30-year) | RBI Retail Direct / NSE goBID; FAR route for FPIs/NRIs |
| SDL | State Dev. Loans (3/5/10-year blended) | ~25–35 bps over comparable G-Sec |
| PSU Bond | NHAI, REC, PFC, NABARD | CRISIL AAA; quasi-sovereign |
| NCD / Corp Bond | HDFC, Tata Capital, L&T Finance, Muthoot, NBFC HY basket | AAA to A-rated; listed on BSE/NSE; TDS on coupon |
| Debt Mutual Fund | Liquid, Overnight, Short Duration, Dynamic Gilt, Credit Risk | SEBI-categorised; post Apr 2023 slab tax regime |
| Bank FD / CD | Bank FD 1yr/3yr, Senior Citizen FD, Corporate FD AAA | DICGC cover up to ₹5L; TDS @10% above threshold |
| Small Savings | NSC, PO MIS, SCSS, RBI FRSB, PPF | MoF quarterly rate resets; NRI-ineligible |
| Sovereign Gold Bond | SGB 8-year | 2.5% p.a. coupon + gold price return; CG exempt on RBI maturity |
| InvIT / REIT | Powergrid InvIT, IRB InvIT, Embassy REIT, Mindspace REIT | SEBI-regulated; partial tax exemption on distributions |
| Subordinated / AT1 | SBI AT1, Axis Bank Tier 2, HDFC Bank AT1 | Basel III; bail-in / PONV risk |
| Structured / MLD | Principal-protected MLD, Non-PP MLD | HNI / institutional; min ₹10L; special LTCG/STCG rules |

---

## Risk profiles

| Profile | Hindi name | Target yield | Avg duration | Max drawdown |
|---|---|---|---|---|
| Conservative | Rakshak (रक्षक) | ~7.0% | ~2y | ~2.5% |
| Moderate | Santulit (संतुलित) | ~7.5% | ~4y | ~5.5% |
| Balanced Growth | Vikassheel (विकासशील) | ~8.0% | ~6y | ~9.0% |
| Growth | Labhdayak (लाभदायक) | ~9.5% | ~5y | ~14% |
| Aggressive | Utsahi (उत्साही) | ~11% | ~5y | ~22% |

---

## Architecture

```
india_fixed_income/
│
├── core/                       Production infrastructure
│   ├── settings.py             pydantic-settings — all config from env, validated at startup
│   ├── logging.py              structlog — JSON in prod, pretty in dev
│   └── exceptions.py           Typed exception hierarchy (PortfolioError, LLMError, ...)
│
├── middleware/                 ASGI middleware stack
│   ├── security.py             RequestID injection, API key auth, security headers
│   └── observability.py        Structured access logging, Prometheus metrics recording
│
├── monitoring/
│   └── metrics.py              Prometheus Counter/Histogram/Gauge definitions
│
├── services/
│   └── portfolio.py            PortfolioService — orchestrates engine + LLM,
│                               adds caching, metrics, retry, audit log
│
├── routers/                    FastAPI routers (thin — delegate to service)
│   ├── portfolio.py            /portfolio/* endpoints
│   ├── llm.py                  /llm/* endpoints (status, models, hot-switch)
│   └── schemas.py              Shared Pydantic response shapes
│
├── analytics/
│   └── __init__.py             Multi-provider LLM layer — Ollama, Anthropic, OpenAI-compat
│                               with auto-fallback chain and tenacity retry
│
├── engine/
│   └── __init__.py             PortfolioEngine — 5-stage overlay pipeline,
│                               weight normalisation, metrics, tax summary, warnings
│
├── models/
│   └── __init__.py             Pydantic v2 domain models — all enums and schemas
│
├── config/
│   ├── universe.py             40-instrument registry (ISIN, yield, duration, tax, NRI flag)
│   └── __init__.py             5 ProfileMeta templates with base allocations
│
├── api/
│   └── __init__.py             FastAPI application factory (create_app)
│
├── ui/
│   └── index.html              Single-page dashboard — Chart.js, LLM switcher panel,
│                               holdings table, analytics charts, tax impact, AI analysis
│
├── tests/
│   └── test_portfolio.py       30 tests — models, engine, overlays, API contracts
│
├── scripts/
│   └── generate_env.py         One-command .env generator with secure random secrets
│
├── deploy/
│   ├── nginx/nginx.conf         TLS termination, per-endpoint rate limiting, gzip
│   ├── prometheus/prometheus.yml Scrape config
│   └── k8s/deployment.yaml      Deployment + HPA + Ingress + non-root SecurityContext
│
├── main.py                     Entry point — CLI demo + uvicorn/gunicorn server
├── Dockerfile                  Multi-stage build (builder → lean production image)
├── docker-compose.yml          Full stack: API + Nginx + Redis + Ollama + Prometheus + Grafana
├── gunicorn.conf.py            Gunicorn worker config (timeout 180s for local LLM)
├── .env.example                Template — copy to .env and fill
├── requirements.txt            Production dependencies
├── requirements-dev.txt        Dev/test tools
└── pyproject.toml              Build config, ruff, pytest
```

---

## Quick start — local development

### 1. Clone and set up a virtual environment

```bash
git clone https://github.com/your-org/india-fixed-income.git
cd india-fixed-income
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
# For dev/test tools as well:
pip install -r requirements.txt -r requirements-dev.txt
```

### 3. Generate your .env file

```bash
python scripts/generate_env.py
```

This generates all secrets automatically (see [Generating your .env file](#generating-your-env-file) for the full explanation).

### 4. Start Ollama and pull a model (recommended — no API key needed)

```bash
# Install Ollama: https://ollama.com/download
ollama serve
ollama pull deepseek-r1:14b     # best for financial reasoning (~9 GB)
# or a smaller option:
ollama pull mistral:7b          # fast, ~5 GB
ollama pull phi4-mini           # smallest, ~3 GB, runs on CPU
```

### 5. Run the server

```bash
PYTHONPATH=. python main.py serve
```

Open **http://localhost:8000** — the dashboard loads immediately.
Swagger docs at **http://localhost:8000/docs** (development mode only).

### 6. Run the CLI demo (optional)

```bash
PYTHONPATH=. python main.py demo
```

---

## Generating your .env file

### Option A — one-command generator (recommended)

```bash
python scripts/generate_env.py
```

Generates all random secrets, writes `.env`, and sets file permissions to `600` (owner-only). Run once per environment.

### Option B — manual generation

**SECRET_KEY** — signs session tokens and internal payloads:

```bash
# macOS / Linux
openssl rand -hex 32

# Any platform (Python)
python3 -c "import secrets; print(secrets.token_hex(32))"
# Example: e78e3042119c443c5996cf522b1b20b9c514d4fc7f47214bc6fc48e7c1bb56cd
```

**API_KEYS** — one key per client (frontend, data pipeline, etc.):

```bash
# Generate key for frontend app
python3 -c "import secrets; print(secrets.token_hex(32))"
# → aab1a2f4691bcc08b14c61ef28d8aecce115e772f1fb07c093c4972787a6f7d5

# Generate key for data pipeline
python3 -c "import secrets; print(secrets.token_hex(32))"
# → 19c63e66df831783bfaf5a6e82da2c6b4751cf9cdfc8faef574b60a135619827
```

Paste comma-separated into `.env`:

```dotenv
API_KEYS=aab1a2f4...key1...,19c63e66...key2...
REQUIRE_API_KEY=true
```

Clients call the API with:

```bash
curl -H "X-API-Key: aab1a2f4..." http://localhost:8000/portfolio/build -d '{...}'
```

**REDIS_PASSWORD** (only if using Redis):

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
# → zdjE4V4A_MJsERmH3QUCbqqs
```

```dotenv
REDIS_PASSWORD=zdjE4V4A_MJsERmH3QUCbqqs
REDIS_URL=redis://:zdjE4V4A_MJsERmH3QUCbqqs@localhost:6379/0
```

**LLM API keys** (only if using cloud providers):

```dotenv
# Anthropic — get from: https://console.anthropic.com
ANTHROPIC_API_KEY=sk-ant-api03-...

# OpenAI — get from: https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-proj-...
```

### Protecting the file

```bash
chmod 600 .env              # owner read/write only
echo '.env' >> .gitignore   # never commit secrets
git status                  # verify .env does NOT appear
```

### Minimal .env for local development

If you just want to run locally with Ollama and no auth:

```dotenv
ENVIRONMENT=development
DEBUG=false
SECRET_KEY=<output of openssl rand -hex 32>
REQUIRE_API_KEY=false
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=deepseek-r1:14b
```

---

## Local LLM setup with Ollama

Ollama is the recommended provider — zero API cost, data never leaves your machine, and no internet dependency.

### Recommended models for India fixed income analysis

| Model | Pull command | VRAM | Why choose it |
|---|---|---|---|
| `deepseek-r1:14b` | `ollama pull deepseek-r1:14b` | ~9 GB | Best chain-of-thought reasoning + math; ideal for multi-step portfolio logic |
| `qwen2.5:14b` | `ollama pull qwen2.5:14b` | ~9 GB | Strong financial + multilingual reasoning; 128k context window |
| `mistral:7b` | `ollama pull mistral:7b` | ~5 GB | Fast responses; good structured-output discipline; low VRAM |
| `llama3.1:8b` | `ollama pull llama3.1:8b` | ~5 GB | Solid all-rounder; large community; 128k context |
| `phi4-mini` | `ollama pull phi4-mini` | ~3 GB | Best quality under 4 GB RAM; runs entirely on CPU |

### Installation

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows — download installer from https://ollama.com/download

# Start the Ollama server
ollama serve

# Pull your chosen model (one-time download)
ollama pull deepseek-r1:14b
```

### Switching models via API (no restart needed)

```bash
curl -X POST http://localhost:8000/llm/switch \
  -H "Content-Type: application/json" \
  -d '{"provider": "ollama", "model": "mistral:7b"}'
```

### Using LM Studio instead of Ollama

LM Studio exposes an OpenAI-compatible endpoint. Set in `.env`:

```dotenv
LLM_PROVIDER=openai
OPENAI_BASE_URL=http://localhost:1234/v1
OPENAI_MODEL=your-loaded-model-name
OPENAI_API_KEY=not-needed
```

---

## REST API reference

### Endpoints

| Method | Path | Description | Auth required |
|---|---|---|---|
| `GET` | `/` | Dashboard UI | No |
| `GET` | `/health` | Liveness check + active LLM info | No |
| `GET` | `/llm/status` | Ollama running state, pulled models, API key presence | Yes* |
| `GET` | `/llm/models` | Curated model recommendations with VRAM and rationale | Yes* |
| `POST` | `/llm/switch` | Hot-swap provider/model without restarting | Yes* |
| `GET` | `/portfolio/profiles` | All five risk profile metadata | Yes* |
| `GET` | `/portfolio/instruments` | Full 40-instrument universe with filters | Yes* |
| `POST` | `/portfolio/build` | Build portfolio — no AI, <50ms, cached | Yes* |
| `POST` | `/portfolio/build-with-ai` | Build portfolio + LLM narrative analysis | Yes* |
| `GET` | `/metrics` | Prometheus metrics (blocked by Nginx in prod) | No |
| `GET` | `/docs` | Swagger UI (development only) | No |

*Auth required only when `REQUIRE_API_KEY=true` in `.env`.

### Portfolio build request schema

```json
{
  "risk_profile":          "moderate",
  "investment_amount_inr": 1000000,
  "horizon":               "medium",
  "rbi_rate_view":         "pause",
  "tax_bracket":           "high",
  "investor_type":         "retail",
  "esg_preference":        false
}
```

| Field | Type | Options | Default |
|---|---|---|---|
| `risk_profile` | enum | `conservative` / `moderate` / `balanced` / `growth` / `aggressive` | — |
| `investment_amount_inr` | float | ₹10,000 – ₹1,000,000,000 | — |
| `horizon` | enum | `short` / `medium` / `long` / `very_long` | `medium` |
| `rbi_rate_view` | enum | `hike` / `pause` / `cut` | `pause` |
| `tax_bracket` | enum | `high` / `medium` / `low` | `medium` |
| `investor_type` | enum | `retail` / `hni` / `corporate` / `nri` | `retail` |
| `esg_preference` | bool | — | `false` |

### Example — build portfolio with API key

```bash
curl -X POST http://localhost:8000/portfolio/build \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "risk_profile": "balanced",
    "investment_amount_inr": 2000000,
    "horizon": "medium",
    "rbi_rate_view": "cut",
    "tax_bracket": "high",
    "investor_type": "hni",
    "esg_preference": true
  }'
```

### Example — build with AI analysis (uses active LLM provider)

```bash
curl -X POST http://localhost:8000/portfolio/build-with-ai \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"risk_profile": "moderate", "investment_amount_inr": 1000000, "horizon": "medium", "rbi_rate_view": "pause", "tax_bracket": "medium", "investor_type": "retail"}'
```

### Example — list instruments with filters

```bash
# NRI-eligible instruments yielding at least 7.5%
curl "http://localhost:8000/portfolio/instruments?nri_eligible=true&min_yield=7.5"

# Only G-Sec instruments
curl "http://localhost:8000/portfolio/instruments?category=G-Sec"
```

### Response structure

```json
{
  "profile_label":       "Balanced Growth",
  "profile_label_hindi": "Vikassheel (विकासशील)",
  "holdings": [
    {
      "instrument": {
        "isin_prefix":       "INE906B07HL9",
        "name":              "NHAI 5-year Bond 7.55% 2029",
        "category":          "PSU Bond",
        "indicative_yield":  7.55,
        "modified_duration": 4.5,
        "credit_rating":     "CRISIL AAA",
        "tax_treatment":     "LTCG @ 10% (listed, >1yr)",
        "nri_eligible":      true
      },
      "weight_pct":                   15.0,
      "amount_inr":                   300000.0,
      "estimated_annual_income_inr":  22650.0
    }
  ],
  "metrics": {
    "weighted_yield_pct":              8.03,
    "annual_income_inr":               160600.0,
    "weighted_duration_years":         5.5,
    "estimated_max_drawdown_pct":      9.0,
    "maturity_bucket_distribution":    {"<1 year": 5.0, "1-5 years": 55.0, "5-10 years": 25.0, "10+ / perpetual": 15.0},
    "category_distribution":           {"G-Sec": 10.0, "NCD / Corp Bond": 35.0, "...": "..."}
  },
  "tax_summary":   [...],
  "warnings":      [...],
  "disclaimers":   [...],
  "ai_analysis":   "[Ollama] 1. This balanced portfolio..."
}
```

---

## Dashboard UI

The single-page dashboard (`ui/index.html`) is served at `http://localhost:8000/`.

**Sidebar** — portfolio inputs (risk profile, investment amount, horizon, RBI rate view, tax bracket, investor type, ESG toggle) and a live LLM provider panel.

**LLM provider panel** — three buttons (Ollama / Claude / OpenAI). Ollama panel shows which models are pulled locally (✓) vs need downloading (↓), per-model VRAM requirements, and a recommendation card for the best model for this task. Switch provider and model at runtime — takes effect on the next build.

**Overview tab** — six metric cards, colour-coded allocation bar with legend, warnings, disclaimers.

**Holdings tab** — full table with instrument name, ISIN, asset class badge, weight bar, INR amount, yield, duration, credit rating, NRI eligibility flag.

**Analytics tab** — four Chart.js charts: donut by asset class (yield in centre), maturity ladder bar, yield-vs-duration bubble chart (bubble size = weight), annual income horizontal bar.

**Tax impact tab** — per-instrument estimated annual income and India-specific tax treatment, with plain-English note on post-Apr 2023 Debt MF regime change.

**AI analysis tab** — LLM narrative with provider badge (🦙 Local · Ollama / ☁️ Anthropic / ⚡ OpenAI-compat). Shows graceful message if LLM is unavailable.

---

## Running tests

```bash
# All 30 tests
PYTHONPATH=. python3 -m pytest tests/ -v

# Specific class
PYTHONPATH=. python3 -m pytest tests/ -v -k TestPortfolioEngine

# With coverage
PYTHONPATH=. python3 -m pytest tests/ --cov=india_fixed_income --cov-report=term-missing
```

Test coverage includes:

- `TestModels` — Pydantic validation, enum constraints, investment floor
- `TestPortfolioEngine` — weights always sum to 100, all 5 profiles build, yield/duration ordering invariants across profiles, rate view direction (hike shortens duration, cut lengthens), horizon direction, NRI eligibility filter, tax bracket tilt, min-investment enforcement, ESG inclusion, tax summary completeness, maturity bucket distribution, large investment amounts
- `TestAPI` — all endpoints, all profiles, filter combinations, invalid payload 422, NRI warning presence, response structure completeness

---

## Portfolio construction logic

The engine applies five overlays sequentially on top of the base profile allocation.

### Stage 1 — RBI rate view

| View | Action |
|---|---|
| Hike | Trims positions with duration > 5y by 30% (max 8pp each); redistributes to shortest-duration slot or adds T-Bill |
| Cut | Trims <1yr positions by 40% (max 10pp); adds weight to Dynamic Bond MF or longest G-Sec |
| Pause | No change |

### Stage 2 — Investment horizon

| Horizon | Action |
|---|---|
| Short (1–3yr) | Caps any instrument with duration > 5y at 10%; overflow to <1yr slot |
| Very Long (15yr+) | Trims <1yr positions by 50%; adds weight to 30yr G-Sec or longest-duration slot |
| Medium / Long | No change |

### Stage 3 — Tax bracket

| Bracket | Action |
|---|---|
| High (30%+) | Reduces Bank FD weight by 40% (max 6pp); redistributes to Debt MF |
| Low / exempt | Scales up Small Savings positions by 20% (capped at 20%) |
| Medium | No change |

### Stage 4 — Investor type

| Type | Action |
|---|---|
| NRI | Removes PPF, NSC, SCSS, PO MIS, RBI FRSB (FEMA-ineligible); adds 10yr G-Sec via FAR route |
| Corporate | Removes retail-only instruments (Senior Citizen FD, SCSS) |
| Retail / HNI | Hard removes instruments where portfolio share < `min_investment` (prevents recommending ₹10L MLDs to ₹50k portfolios) |

### Stage 5 — ESG preference

Reduces Bank FD weight by 25% (max 5pp); redistributes to InvIT/REIT positions. Adds Powergrid InvIT if none present.

### Weight normalisation

After all overlays, weights are scaled proportionally to sum to exactly 100%, with floating-point residual corrected on the largest position.

---

## LLM providers

The analytics layer (`analytics/__init__.py`) supports three provider backends behind a single `generate_ai_analysis()` function. Provider priority and fallback are fully configurable.

### Provider comparison

| Provider | Setup | Cost | Privacy | Speed | Quality |
|---|---|---|---|---|---|
| Ollama (local) | `ollama pull deepseek-r1:14b` | Zero | Data on-device | 10–40s (14B) | Excellent |
| Anthropic Claude | `ANTHROPIC_API_KEY=sk-ant-...` | ~$0.015/call | Cloud | 3–8s | Frontier |
| OpenAI / LM Studio | `OPENAI_API_KEY=...` | Varies | Cloud / local | 3–30s | High |

### Fallback chain

When `LLM_FALLBACK_ENABLED=true` (default), if the primary provider fails the engine automatically tries the next one. Order: Ollama → Anthropic → OpenAI. Portfolios are always returned — AI analysis degrades gracefully with a clear message if all providers fail.

### Switching providers at runtime

```bash
# Switch to Ollama with a specific model
curl -X POST http://localhost:8000/llm/switch \
  -d '{"provider": "ollama", "model": "qwen2.5:14b"}'

# Switch to Anthropic
curl -X POST http://localhost:8000/llm/switch \
  -d '{"provider": "anthropic", "model": "claude-opus-4-6"}'
```

### Environment variables for LLM

```dotenv
LLM_PROVIDER=ollama               # primary provider
LLM_FALLBACK_ENABLED=true         # try next provider on failure
LLM_TIMEOUT_SECONDS=120           # generous for local models
LLM_TEMPERATURE=0.3               # low for factual financial analysis
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=deepseek-r1:14b
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...
OPENAI_BASE_URL=https://api.openai.com/v1   # or LM Studio URL
```

---

## Tax framework

India-specific tax rules are embedded in `config/universe.py` for every instrument and surfaced in the `tax_summary` response field.

| Instrument | Tax treatment |
|---|---|
| G-Sec / SDL coupon | Taxable at slab rate |
| G-Sec / SDL capital gain (listed, >1yr) | LTCG @ 10% without indexation |
| Debt Mutual Fund (post 1 Apr 2023) | All gains taxable at slab rate — no LTCG benefit regardless of holding period |
| Bank FD interest | Taxable at slab; TDS @10% above ₹40,000/yr (₹50,000 for senior citizens) |
| Corporate FD interest | Taxable at slab; no DICGC cover |
| NSC interest | Auto-reinvested and taxable at slab; Sec 80C deduction on contribution |
| SCSS / PO MIS interest | Taxable at slab; TDS applicable |
| PPF | EEE — contribution, interest, and maturity all fully exempt; Sec 80C |
| SGB coupon | Taxable at slab (2.5% p.a.) |
| SGB capital gain on RBI maturity | Fully exempt; LTCG @ 20% with indexation if sold on exchange before maturity |
| InvIT / REIT distributions | Partly exempt (return of capital), partly taxable (interest + dividend) — split varies quarterly |
| AT1 / Tier 2 bond coupon | Taxable at slab |
| MLD (listed, held >1yr) | LTCG @ 10% |
| MLD (held <1yr) | STCG @ 30% |
| NCD coupon (listed) | Taxable at slab; TDS applicable; LTCG @ 10% on capital gain if held >1yr |

> **Critical note on Debt MF taxation:** Prior to 1 April 2023, Debt MFs held for more than 3 years qualified for LTCG at 20% with indexation. This benefit was removed by the Finance Act 2023. All Debt MF gains are now taxed at the investor's income slab rate regardless of holding period. Always consult a qualified CA for your specific tax position.

---

## Production deployment

### Option A — Docker Compose (recommended for single server)

```bash
# 1. Generate secrets
python scripts/generate_env.py

# 2. Edit .env — set ALLOWED_ORIGINS, REQUIRE_API_KEY=true, your domain

# 3. Build and start the full stack
docker compose build
docker compose up -d

# 4. Pull the LLM model into the Ollama container (one-time)
docker exec india_fi_ollama ollama pull deepseek-r1:14b

# 5. Verify
curl https://your-domain.com/health
```

Stack includes: **API** (4 gunicorn workers) + **Nginx** (TLS, rate limiting) + **Redis** (cache) + **Ollama** (local LLM) + **Prometheus** (metrics) + **Grafana** (dashboards at port 3001).

### Option B — Kubernetes

```bash
# 1. Build and push image
docker build -t your-registry/india-fi:2.0.0 .
docker push your-registry/india-fi:2.0.0

# 2. Fill in secrets in deploy/k8s/deployment.yaml (or use external secret manager)

# 3. Apply manifests
kubectl apply -f deploy/k8s/deployment.yaml

# 4. Check rollout
kubectl rollout status deployment/india-fi-api -n india-fi
kubectl get pods -n india-fi
```

The manifest includes: Deployment (2 replicas, RollingUpdate), HPA (2–10 pods, 70% CPU threshold), Ingress (nginx + cert-manager TLS), non-root SecurityContext.

### Option C — Bare server with systemd

```bash
# Install and configure
pip install -r requirements.txt
python scripts/generate_env.py

# Create systemd service
sudo tee /etc/systemd/system/india-fi.service << EOF
[Unit]
Description=India Fixed Income API
After=network.target

[Service]
User=appuser
WorkingDirectory=/opt/india-fixed-income
EnvironmentFile=/opt/india-fixed-income/.env
ExecStart=/opt/india-fixed-income/.venv/bin/gunicorn india_fixed_income.api:app --config gunicorn.conf.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now india-fi
```

---

## Environment variables reference

### Application

| Variable | Default | Description |
|---|---|---|
| `ENVIRONMENT` | `production` | `development` / `staging` / `production` |
| `DEBUG` | `false` | Must be `false` in production |
| `SECRET_KEY` | — | 64-char hex string — generate with `openssl rand -hex 32` |
| `APP_VERSION` | `2.0.0` | Used in health check and Sentry release |

### Server

| Variable | Default | Description |
|---|---|---|
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8000` | Listen port |
| `WORKERS` | `4` | Gunicorn worker count (recommendation: 2×CPU+1) |
| `LOG_LEVEL` | `info` | `debug` / `info` / `warning` / `error` |

### Security

| Variable | Default | Description |
|---|---|---|
| `REQUIRE_API_KEY` | `false` | Set `true` in production |
| `API_KEYS` | `""` | Comma-separated keys — generate with `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `API_KEY_HEADER` | `X-API-Key` | Header name clients send the key in |
| `ALLOWED_ORIGINS` | `http://localhost:*` | Comma-separated CORS origins — set to your domain in production |
| `ENABLE_SECURITY_HEADERS` | `true` | CSP, HSTS, X-Frame-Options, X-XSS-Protection |

### LLM

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | Primary provider: `ollama` / `anthropic` / `openai` |
| `LLM_FALLBACK_ENABLED` | `true` | Try next provider if primary fails |
| `LLM_TIMEOUT_SECONDS` | `120` | Request timeout — keep high for local 14B models |
| `LLM_TEMPERATURE` | `0.3` | Low for factual financial analysis |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `deepseek-r1:14b` | Active Ollama model |
| `ANTHROPIC_API_KEY` | `""` | From console.anthropic.com |
| `OPENAI_API_KEY` | `""` | From platform.openai.com or LM Studio |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Set to `http://localhost:1234/v1` for LM Studio |

### Infrastructure

| Variable | Default | Description |
|---|---|---|
| `REDIS_URL` | `""` | `redis://:password@host:6379/0` — leave empty to use in-memory cache |
| `REDIS_PASSWORD` | `""` | Redis auth password |
| `CACHE_TTL_SECONDS` | `300` | Portfolio build cache TTL (5 minutes) |
| `SENTRY_DSN` | `""` | Sentry project DSN — leave empty to disable |
| `METRICS_ENABLED` | `true` | Expose `/metrics` for Prometheus scraping |

---

## Monitoring and observability

### Prometheus metrics

All metrics are exposed at `GET /metrics` (blocked by Nginx from public; accessible internally for Prometheus).

| Metric | Type | Labels | Description |
|---|---|---|---|
| `http_requests_total` | Counter | method, path, status | Total HTTP requests |
| `http_request_duration_seconds` | Histogram | method, path | Request latency |
| `portfolio_builds_total` | Counter | risk_profile, investor_type, with_ai | Portfolio builds |
| `portfolio_build_duration_seconds` | Histogram | risk_profile | Build latency |
| `llm_requests_total` | Counter | provider, model, status | LLM analysis calls |
| `llm_request_duration_seconds` | Histogram | provider, model | LLM latency |
| `portfolio_yield_pct` | Histogram | — | Distribution of portfolio yields |
| `portfolio_amount_inr` | Histogram | — | Distribution of investment amounts |

### Grafana dashboards

Grafana is included in the Docker Compose stack at `http://localhost:3001` (default login: `admin` / `GRAFANA_PASSWORD` from `.env`). Import dashboards from `deploy/grafana/dashboards/`.

### Structured logs

In production (`ENVIRONMENT=production`), all logs are emitted as JSON for ingestion by Datadog, CloudWatch, Loki, or any log aggregator:

```json
{
  "timestamp": "2026-06-22T20:00:00Z",
  "level": "info",
  "event": "portfolio_built",
  "profile": "balanced",
  "amount": 2000000,
  "yield_pct": 8.03,
  "instruments": 10,
  "elapsed_ms": 12.4,
  "request_id": "a3f2b1c4-...",
  "environment": "production"
}
```

Every request gets a unique `X-Request-ID` header for distributed tracing.

---

## Security

### API key authentication

When `REQUIRE_API_KEY=true`, all endpoints except `/`, `/health`, and `/docs` require the `X-API-Key` header. Keys are set in `API_KEYS` as a comma-separated list — generate each with `python3 -c "import secrets; print(secrets.token_hex(32))"`.

### Security headers (applied automatically)

| Header | Value |
|---|---|
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `X-XSS-Protection` | `1; mode=block` |
| `Content-Security-Policy` | Allows self + cdnjs for Chart.js |
| `Strict-Transport-Security` | `max-age=31536000` (production only) |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |

### Docker security

The production image runs as a non-root user (`uid=1001`). The Kubernetes manifest sets `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, and `capabilities: drop: [ALL]`.

### Nginx rate limiting (per endpoint)

| Endpoint | Rate limit | Burst |
|---|---|---|
| `/portfolio/build-with-ai` | 10 req/min | 5 |
| `/portfolio/build` | 30 req/min | 10 |
| All other routes | 60 req/min | 20 |

---

## Live yield feed integration

Instrument yields in `config/universe.py` are hardcoded indicative rates. For production, replace them with live data from these sources:

| Source | URL | Data |
|---|---|---|
| CCIL | ccillidia.com | G-Sec and SDL yield curves (daily) |
| RBI | rbi.org.in | T-Bill auction cut-off yields (weekly) |
| NSE Bond Platform | nseindia.com | NCD / PSU bond traded yields |
| AMFI | amfiindia.com | Debt MF portfolio YTM (monthly factsheet) |
| BSE | bseindia.com | InvIT / REIT distribution history |

Suggested integration pattern:

```python
from india_fixed_income.config.universe import INSTRUMENT_MAP

def refresh_yields(yield_feed: dict[str, float]) -> None:
    """
    yield_feed: {isin_prefix: new_yield_pct}
    Call this at startup and on a schedule (e.g. every morning at 9 AM IST).
    """
    for isin, yield_pct in yield_feed.items():
        if isin in INSTRUMENT_MAP:
            old = INSTRUMENT_MAP[isin]
            INSTRUMENT_MAP[isin] = old.model_copy(update={"indicative_yield": yield_pct})
```

---

## Production deployment checklist

Before going live, verify every item:

- [ ] `python scripts/generate_env.py` — all secrets freshly generated
- [ ] `SECRET_KEY` set to 64-char hex string
- [ ] `REQUIRE_API_KEY=true` and `API_KEYS` contains at least one key
- [ ] `ALLOWED_ORIGINS` set to your actual frontend domain (not `*`)
- [ ] `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Ollama running with at least one model pulled (or cloud API key set)
- [ ] `.env` has permissions `600` and is in `.gitignore`
- [ ] TLS certificate in `deploy/nginx/ssl/` (or cert-manager in K8s)
- [ ] `SENTRY_DSN` set for error tracking
- [ ] Redis URL configured for distributed caching (if horizontal scaling)
- [ ] Instrument yields connected to a live data feed (CCIL / NSE / AMFI)
- [ ] `SEBI_DISCLAIMER=true` banner wired into the UI
- [ ] Tax treatment table reviewed against current Union Budget and RBI Master Circulars

---

## Disclaimers

This software is provided for educational and research purposes only.

- It does **not** constitute SEBI-registered investment advice.
- Yields shown are indicative mid-market rates and will differ from executable prices at any given time.
- Past performance of any asset class does not guarantee future returns.
- NRI investors must ensure compliance with FEMA, RBI master directions, and applicable DTAA provisions before investing.
- Tax treatment descriptions are based on Indian tax law as understood at the time of writing and may change after Union Budget announcements or RBI/SEBI regulatory amendments. Always consult a qualified CA or tax advisor for personalised advice.
- The LLM-generated analysis is a computational output and should not be treated as professional financial advice.
- The authors accept no liability for investment decisions made based on this software.

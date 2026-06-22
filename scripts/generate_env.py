#!/usr/bin/env python3
"""
generate_env.py — one-time secret generator for .env
Run: python scripts/generate_env.py
"""
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT   = Path(__file__).parent.parent
DOTENV = ROOT / ".env"


def token_hex()     -> str: return secrets.token_hex(32)
def token_urlsafe() -> str: return secrets.token_urlsafe(24)


def main():
    if DOTENV.exists():
        ans = input(f".env already exists at {DOTENV}\nOverwrite? [y/N] ").strip().lower()
        if ans != "y":
            print("Aborted — existing .env preserved.")
            sys.exit(0)

    sk  = token_hex()
    k1  = token_hex()
    k2  = token_hex()
    rp  = token_urlsafe()
    gp  = token_urlsafe()
    ts  = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    content = f"""\
# ==============================================================================
# India Fixed Income Portfolio Builder — Environment File
# Generated: {ts}
# NEVER commit this file. Add .env to your .gitignore.
# ==============================================================================

# ── Application ────────────────────────────────────────────────────────────────
APP_NAME=India Fixed Income Portfolio Builder
APP_VERSION=2.0.0
ENVIRONMENT=production
DEBUG=false
SECRET_KEY={sk}

# ── Server ─────────────────────────────────────────────────────────────────────
HOST=0.0.0.0
PORT=8000
WORKERS=4
LOG_LEVEL=info

# ── CORS (comma-separated — replace with your domain) ──────────────────────────
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000

# ── API Security ───────────────────────────────────────────────────────────────
# Set REQUIRE_API_KEY=true once you are ready to lock down the API.
# Clients must send:  X-API-Key: <key>
# Generate additional keys by running this script again.
REQUIRE_API_KEY=false
API_KEYS={k1},{k2}
API_KEY_HEADER=X-API-Key

# ── Rate Limiting ──────────────────────────────────────────────────────────────
RATE_LIMIT_BUILD=30/minute
RATE_LIMIT_BUILD_AI=10/minute
RATE_LIMIT_LLM_SWITCH=20/minute

# ── LLM — Primary provider ─────────────────────────────────────────────────────
# Options: ollama | anthropic | openai
LLM_PROVIDER=ollama
LLM_FALLBACK_ENABLED=true
LLM_TIMEOUT_SECONDS=120
LLM_MAX_TOKENS=700
LLM_TEMPERATURE=0.3

# ── Ollama (local, recommended — no API cost, data stays on device) ────────────
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=deepseek-r1:14b

# ── Anthropic (cloud fallback) ─────────────────────────────────────────────────
# Get key: https://console.anthropic.com
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-opus-4-6

# ── OpenAI-compatible (cloud or LM Studio) ─────────────────────────────────────
# For LM Studio: set OPENAI_BASE_URL=http://localhost:1234/v1
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o

# ── Redis (optional — remove comment to enable distributed caching) ────────────
# REDIS_URL=redis://:{rp}@localhost:6379/0
REDIS_PASSWORD={rp}
CACHE_TTL_SECONDS=300

# ── Monitoring ─────────────────────────────────────────────────────────────────
# Get Sentry DSN: https://sentry.io
SENTRY_DSN=
METRICS_ENABLED=true
METRICS_PATH=/metrics

# ── Grafana dashboard password ─────────────────────────────────────────────────
GRAFANA_PASSWORD={gp}

# ── Security headers ───────────────────────────────────────────────────────────
ENABLE_SECURITY_HEADERS=true
"""

    DOTENV.write_text(content)
    DOTENV.chmod(0o600)   # owner read/write only — no group or world access

    print(f"""
✅  .env written to: {DOTENV}
    Permissions set to 600 (owner-only read/write)

Generated secrets
─────────────────
  SECRET_KEY      : {sk[:16]}…  (64 hex chars total)
  API key 1       : {k1[:16]}…
  API key 2       : {k2[:16]}…
  Redis password  : {rp[:12]}…
  Grafana password: {gp[:12]}…

Next steps
──────────
  1. Open .env and fill in any blank values you need:
       ANTHROPIC_API_KEY — if you want cloud LLM fallback
       OPENAI_API_KEY    — if using OpenAI or LM Studio
       SENTRY_DSN        — if you want error tracking
       ALLOWED_ORIGINS   — replace localhost with your real domain

  2. Start Ollama and pull the model:
       ollama serve
       ollama pull deepseek-r1:14b

  3. Start the server:
       PYTHONPATH=. python main.py serve

  4. Test the API:
       curl http://localhost:8000/health

  ⚠  Never commit .env to git.  Run once:
       echo '.env' >> .gitignore
""")


if __name__ == "__main__":
    main()

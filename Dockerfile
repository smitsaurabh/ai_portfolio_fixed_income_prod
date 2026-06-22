# ==============================================================================
# India Fixed Income Portfolio Builder — Multi-stage Dockerfile
# ==============================================================================
# Stage 1: dependency builder
# Stage 2: lean production image (non-root, no dev tools)
# ==============================================================================

# ── Stage 1: Builder ──────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# Install build deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python deps into a virtual env
COPY requirements.txt .
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip && \
    /opt/venv/bin/pip install -r requirements.txt

# ── Stage 2: Production image ─────────────────────────────────────────────────
FROM python:3.12-slim AS production

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PATH="/opt/venv/bin:$PATH"

# Non-root user for security
RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Copy virtual env from builder
COPY --from=builder /opt/venv /opt/venv

# Copy application source (exclude dev files)
COPY --chown=appuser:appgroup india_fixed_income/ ./india_fixed_income/
COPY --chown=appuser:appgroup gunicorn.conf.py .

# Switch to non-root
USER appuser

# Expose API port
EXPOSE 8000

# Health check — used by Docker Compose, Kubernetes, ECS
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health', timeout=5).raise_for_status()"

# Production entrypoint — gunicorn manages uvicorn workers
CMD ["gunicorn", "india_fixed_income.api:app", \
     "--config", "gunicorn.conf.py"]

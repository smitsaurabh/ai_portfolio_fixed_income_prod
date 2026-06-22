"""
Gunicorn configuration for production.
Manages multiple uvicorn worker processes for concurrency.

Start: gunicorn india_fixed_income.api:app --config gunicorn.conf.py
"""
import multiprocessing
import os

# ── Worker config ──────────────────────────────────────────────────────────────
workers     = int(os.environ.get("WORKERS", multiprocessing.cpu_count() * 2 + 1))
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
timeout     = 180          # generous for slow local LLM calls (deepseek-r1:14b)
keepalive   = 5
graceful_timeout = 30

# ── Server socket ──────────────────────────────────────────────────────────────
bind        = f"{os.environ.get('HOST', '0.0.0.0')}:{os.environ.get('PORT', '8000')}"
backlog     = 2048

# ── Logging ────────────────────────────────────────────────────────────────────
loglevel    = os.environ.get("LOG_LEVEL", "info")
accesslog   = "-"           # stdout — captured by container log driver
errorlog    = "-"           # stdout
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# ── Process naming ─────────────────────────────────────────────────────────────
proc_name   = "india-fixed-income"

# ── Lifecycle hooks ────────────────────────────────────────────────────────────
def on_starting(server):
    server.log.info("Gunicorn starting — %d workers", workers)

def worker_exit(server, worker):
    server.log.info("Worker %d exiting", worker.pid)

def on_exit(server):
    server.log.info("Gunicorn shutting down")

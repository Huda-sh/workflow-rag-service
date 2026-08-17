# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STORAGE_DIR=/app/data/storage \
    QDRANT_PATH=/app/data/qdrant_storage

WORKDIR /app

# System deps:
#   default-jre-headless -> opendataloader-pdf shells out to a bundled Java CLI jar for PDF OCR fallback
#   curl                 -> container healthcheck
#   util-linux           -> setpriv, used below to drop from root to appuser at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
        default-jre-headless \
        curl \
        util-linux \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# Local fallback data dirs (overridden by a mounted volume at /app/data in production).
# Embedding/reranking run against Jina AI's hosted API (see app/services/embedding_service.py
# and app/services/reranker.py), not a locally-loaded model, so there's no multi-GB model
# download/bake step in this image - that used to make builds/exports slow or time out.
RUN mkdir -p /app/data/storage /app/data/qdrant_storage \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD curl -f "http://localhost:${PORT:-8000}/health" || exit 1

# Stays root at container start on purpose: Railway Volumes (and docker-compose bind mounts)
# attach fresh at start time and are root-owned, which shadows the chown done above at build
# time. Reclaim ownership here, then drop from root to the unprivileged appuser to run uvicorn.
CMD if [ "$(id -u)" = "0" ]; then \
        mkdir -p "${STORAGE_DIR:-/app/data/storage}" "${QDRANT_PATH:-/app/data/qdrant_storage}" && \
        chown -R appuser:appuser /app/data && \
        exec setpriv --reuid=appuser --regid=appuser --init-groups \
            uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"; \
    else \
        exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"; \
    fi

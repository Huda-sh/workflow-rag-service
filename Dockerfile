# syntax=docker/dockerfile:1
FROM python:3.12-slim

# --- Build-time model selection (must match app/config/settings.py defaults,
# override with --build-arg if you deploy with different EMBEDDING_MODEL/RERANKER_MODEL) ---
ARG EMBEDDING_MODEL=BAAI/bge-m3
ARG RERANKER_MODEL=BAAI/bge-reranker-base

# Optional: a free read-only token (huggingface.co/settings/tokens) lifts HF Hub's anonymous
# rate limit, which is what actually throttles the model download below. Railway forwards a
# service variable of the same name into the build automatically when declared as ARG here.
ARG HF_TOKEN=""

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    EMBEDDING_MODEL=${EMBEDDING_MODEL} \
    RERANKER_MODEL=${RERANKER_MODEL} \
    STORAGE_DIR=/app/data/storage \
    QDRANT_PATH=/app/data/qdrant_storage

WORKDIR /app

# System deps:
#   default-jre-headless -> opendataloader-pdf shells out to a bundled Java CLI jar for PDF OCR fallback
#   libgomp1             -> required by torch's CPU kernels
#   curl                 -> container healthcheck
#   util-linux           -> setpriv, used below to drop from root to appuser at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
        default-jre-headless \
        libgomp1 \
        curl \
        util-linux \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install CPU-only torch explicitly first so sentence-transformers' torch dependency
# resolves against it instead of pulling ~2.7GB of CUDA wheels.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

# Bake the embedding + reranker models into the image so the container never has to hit
# HuggingFace on cold start (matches main.py's eager-loading lifespan warmup).
# HF_TOKEN is passed inline (not via ENV) so it isn't persisted into the final image's runtime config.
# Kept above `COPY app/` on purpose: this layer only depends on the ARGs above, so it stays
# cached across app-code deploys instead of re-downloading ~3.5GB on every build.
RUN HF_TOKEN=${HF_TOKEN} python -c "\
from sentence_transformers import SentenceTransformer, CrossEncoder; \
import os; \
SentenceTransformer(os.environ['EMBEDDING_MODEL']); \
CrossEncoder(os.environ['RERANKER_MODEL'])"

# Models are already baked into HF_HOME above; forbid any runtime network call to HuggingFace
# (sentence-transformers otherwise pings the Hub on every load to check for a newer revision,
# which can hang or stall startup if outbound access is slow/restricted on the host).
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

COPY app/ ./app/

# Local fallback data dirs (overridden by a mounted volume at /app/data in production)
RUN mkdir -p /app/data/storage /app/data/qdrant_storage \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app

EXPOSE 8000

# HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
#     CMD curl -f "http://localhost:${PORT:-8000}/health" || exit 1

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

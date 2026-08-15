# syntax=docker/dockerfile:1
FROM python:3.12-slim

# --- Build-time model selection (must match app/config/settings.py defaults,
# override with --build-arg if you deploy with different EMBEDDING_MODEL/RERANKER_MODEL) ---
ARG EMBEDDING_MODEL=BAAI/bge-m3
ARG RERANKER_MODEL=BAAI/bge-reranker-base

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
RUN apt-get update && apt-get install -y --no-install-recommends \
        default-jre-headless \
        libgomp1 \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install CPU-only torch explicitly first so sentence-transformers' torch dependency
# resolves against it instead of pulling ~2.7GB of CUDA wheels.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# Bake the embedding + reranker models into the image so the container never has to hit
# HuggingFace on cold start (matches main.py's eager-loading lifespan warmup).
RUN python -c "\
from sentence_transformers import SentenceTransformer, CrossEncoder; \
import os; \
SentenceTransformer(os.environ['EMBEDDING_MODEL']); \
CrossEncoder(os.environ['RERANKER_MODEL'])"

# Local fallback data dirs (overridden by a mounted volume at /app/data in production)
RUN mkdir -p /app/data/storage /app/data/qdrant_storage \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD curl -f "http://localhost:${PORT:-8000}/health" || exit 1

# Railway injects $PORT at runtime; default to 8000 for local `docker run`.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

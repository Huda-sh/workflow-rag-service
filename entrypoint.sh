#!/bin/sh
set -e

# Volumes (Railway Volumes, or a docker-compose bind mount) attach to the container fresh at
# start time and are root-owned, which shadows the chown the image did at build time. Reclaim
# ownership here, then drop from root to the unprivileged appuser before running the app.
if [ "$(id -u)" = "0" ]; then
    mkdir -p "${STORAGE_DIR:-/app/data/storage}" "${QDRANT_PATH:-/app/data/qdrant_storage}"
    chown -R appuser:appuser /app/data
    exec setpriv --reuid=appuser --regid=appuser --init-groups \
        uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
else
    exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
fi

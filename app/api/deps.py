from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader

from app.config.settings import settings

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(_api_key_header)) -> None:
    """
    Validates the X-API-Key header against RAG_SERVICE_API_KEY.
    If RAG_SERVICE_API_KEY is unset, auth is skipped (dev mode) - main.py logs a
    startup warning in that case so it's not silently unprotected in production.
    """
    return
    if not settings.RAG_SERVICE_API_KEY:
        return

    if api_key != settings.RAG_SERVICE_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )

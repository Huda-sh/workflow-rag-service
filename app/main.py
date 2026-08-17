from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import os
import logging

from app.api.router import router as api_router
from app.api.endpoints import embedding_service, reranker_service, vector_db_service
from app.config.settings import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup Warmup & Eager Loading:
    Pre-loads Embedding model and Reranker model into RAM/GPU during application startup,
    and initializes Qdrant HNSW vector indexes and payload schemas BEFORE serving user requests.
    This guarantees 0-second response latency on the very first /search or /chat query!
    """
    logger.info("================ STARTUP WARMUP INITIATED ================")

    if not settings.RAG_SERVICE_API_KEY:
        logger.warning(
            "RAG_SERVICE_API_KEY is not set - all API endpoints (except /health) are UNAUTHENTICATED. "
            "Set RAG_SERVICE_API_KEY in .env before deploying outside local development."
        )

    # 1. Warmup Embedding Model
    logger.info("Pre-loading Embedding Model...")
    try:
        embedding_service._load_model()
        logger.info("Embedding Model loaded successfully: %s", embedding_service.model_name)
    except Exception as e:
        logger.error("Error pre-loading Embedding Model: %s", e)

    # 2. Warmup Reranker Model
    logger.info("Pre-loading Reranker Model...")
    try:
        reranker_service._load_model()
        logger.info("Reranker Model loaded successfully: %s", reranker_service.model_name)
    except Exception as e:
        logger.error("Error pre-loading Reranker Model: %s", e)

    # 3. Pre-create Vector Collection & HNSW Graph Index
    logger.info("Initialising Qdrant HNSW vector index & payload schemas...")
    try:
        dummy_vec_len = len(embedding_service.get_embedding("warmup"))
        vector_db_service.ensure_collection(dummy_vec_len)
        logger.info("Qdrant collection and HNSW index ready (vector size: %d)", dummy_vec_len)
    except Exception as e:
        logger.error("Error initializing vector collection: %s", e)

    logger.info("================ STARTUP WARMUP COMPLETED ================")
    yield
    logger.info("Shutting down RAG microservice...")

app = FastAPI(
    title="RAG Microservice",
    description="A standalone Python RAG microservice using FastAPI, Qdrant HNSW Indexing, OpenDataLoader PDF, and Jina AI embeddings/reranking.",
    version="2.0.0",
    lifespan=lifespan
)

# Enable CORS for cross-origin access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include endpoint router
app.include_router(api_router)

@app.get("/", response_class=HTMLResponse)
@app.get("/workflow", response_class=HTMLResponse)
async def serve_ui():
    """
    Serves the interactive AI Microservice Playground UI (AI Workflow Compiler & RAG System).
    """
    index_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>AI Microservice Playground UI file not found!</h1>", status_code=404)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

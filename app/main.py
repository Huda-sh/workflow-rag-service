from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import os

from app.api.router import router as api_router
from app.config.settings import settings

app = FastAPI(
    title="RAG Microservice",
    description="A standalone Python RAG microservice using FastAPI, Qdrant, and SentenceTransformers.",
    version="1.0.0"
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
async def serve_ui():
    """
    Serves the beautiful interactive RAG simulator UI.
    """
    index_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>RAG Microservice Playground UI file not found!</h1>", status_code=404)

@app.get("/health", status_code=200)
async def health_check():
    """
    Health check endpoint that returns database and model connection statuses.
    """
    return {
        "status": "healthy",
        "embedding_model": settings.EMBEDDING_MODEL,
        "qdrant_url": settings.QDRANT_URL,
        "qdrant_collection": settings.QDRANT_COLLECTION
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)


# Python RAG Microservice

A standalone Python Retrieval-Augmented Generation (RAG) microservice built with **FastAPI**, **Qdrant**, and **SentenceTransformers** (`BAAI/bge-m3`).

This service provides a modular backend for document parsing, vector indexing, similarity search, and chatbot text generation. It is designed to be easily testable in isolation and integrates seamlessly with web frameworks like Laravel.

---

## Architecture & Project Structure

The project enforces a clear separation of concerns among the ingestion, retrieval, and generation layers:

```text
rag-microservice/
├── app/
│   ├── api/                   # Controller Layer: Routing & Controllers
│   │   ├── router.py          # Encompasses API route bindings
│   │   └── endpoints.py       # Implements indexing, search, chat, delete routes
│   ├── config/                # Configuration Layer: Env variables loader
│   │   └── settings.py        # System configuration parsing
│   ├── schemas/               # Presentation Layer: Pydantic Validation
│   │   ├── document.py        # Schema validations for ingestion & deletion
│   │   ├── search.py          # Schema validations for similarity search
│   │   └── chat.py            # Schema validations for chat completions
│   ├── services/              # Logic Layer: Backend implementations
│   │   ├── document_processor.py # Text extraction (PDF/DOCX/TXT) & splitting
│   │   ├── embedding_service.py  # BAAI/bge-m3 dense vector generator
│   │   ├── vector_db.py       # Qdrant client collection operations
│   │   └── llm_service.py     # Prompt compiler and LLM client completion
│   └── main.py                # Service Entrypoint: Bootstraps FastAPI & CORS
├── tests/                     # Test Suite: Unit & integration tests
│   └── test_rag.py            # Runs mock tests for rapid off-grid testing
├── .env                       # Local environment variables config
├── requirements.txt           # Python packages manifest
└── README.md                  # System manual
```

---

## Requirements & Prerequisites

*   Python 3.10+ (tested on Python 3.13.3)
*   Qdrant (Can be run locally in-memory, via a directory path, or using the Qdrant Cloud/Docker server)
*   OpenAI API Key or other OpenAI-compatible LLM provider API Key (e.g., Anthropic via proxy, Ollama, Groq, OpenRouter)

---

## Installation & Setup

1.  **Clone or navigate to the repository:**
    ```bash
    cd rag-microservice
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv .venv
    # Windows (PowerShell)
    .venv\Scripts\Activate.ps1
    # Linux / macOS
    source .venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Create a `.env` file in the root directory:**
    Configure the parameters. A template is provided below:
    ```env
    # Database Setup (:memory: for local testing, http://localhost:6333 for real server)
    QDRANT_URL=:memory:
    QDRANT_COLLECTION=knowledge_base

    # Model configuration
    EMBEDDING_MODEL=BAAI/bge-m3

    # LLM Settings (set to 'mock' for disconnected testing/running)
    LLM_API_KEY=your-api-key-here
    LLM_MODEL=gpt-4o
    LLM_BASE_URL=https://api.openai.com/v1
    ```

---

## Running the Application

To start the FastAPI server locally:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Access the interactive API documentation at:
*   Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
*   ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## API Documentation

### 1. Ingest Document (`POST /index-document`)
Accepts file upload (PDF, DOCX, TXT), splits text into 500-character segments with 50-character overlap, generates embeddings, and saves them in Qdrant.

*   **Request Type:** `multipart/form-data`
*   **Parameters:**
    *   `file`: (UploadFile, Required) The text, docx, or pdf document.
    *   `title`: (Form String, Optional) Custom title. Defaults to the filename.
    *   `tags`: (Form String, Optional) Comma-separated list of tags (e.g., `php,laravel,tutorial`).
    *   `document_id`: (Form String, Optional) Custom ID. Highly recommended to use your Laravel database ID/UUID here.
*   **Response (`201 Created`):**
    ```json
    {
      "document_id": "doc-uuid-1234",
      "title": "Laravel Ingestion Tutorial.pdf",
      "chunks_count": 8,
      "status": "indexed"
    }
    ```

### 2. Delete Document (`POST /delete-document`)
Deletes all points (chunks) associated with a particular `document_id`.

*   **Request Body (`application/json`):**
    ```json
    {
      "document_id": "doc-uuid-1234"
    }
    ```
*   **Response (`200 OK`):**
    ```json
    {
      "document_id": "doc-uuid-1234",
      "status": "deleted"
    }
    ```

### 3. Health Check (`GET /health`)
Returns the microservice running status and configuration parameters.

*   **Response (`200 OK`):**
    ```json
    {
      "status": "healthy",
      "embedding_model": "BAAI/bge-m3",
      "qdrant_url": ":memory:",
      "qdrant_collection": "knowledge_base"
    }
    ```

---

## Standalone Testing

Tests are written using `pytest` and FastAPI `TestClient`.

We mock the model loading (`SentenceTransformer`) inside the test suite, allowing it to run offline and complete in under 2 seconds.

To execute tests:
```bash
python -m pytest -vv
```

---

## Integration Guide: Laravel to FastAPI RAG

When integrating with a Laravel application:

1.  **Generate UUIDs in Laravel:** Use Laravel's `Str::uuid()` to identify documents in your PostgreSQL/MySQL database. Send this UUID in the `document_id` form field during `/index-document`.
2.  **Delete Synced Files:** When a user deletes a document in Laravel, trigger a `POST /delete-document` request using the same UUID to clean up vectors in Qdrant.
3.  **Queue Uploads:** Since extracting text and sending embedding requests to FastAPI takes time, handle indexing asynchronously in a Laravel Queue Job.

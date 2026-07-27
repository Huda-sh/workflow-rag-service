# RAG Service — Enterprise Intelligent Knowledge Base & Search Engine
# منصة RAG الذكية لفهرسة المستندات والمحادثة

A standalone Enterprise Retrieval-Augmented Generation (RAG) Microservice & Web Platform built with **FastAPI**, **FastHTML**, **Qdrant Vector Database**, **SentenceTransformers (`BAAI/bge-m3`)**, **CrossEncoder Reranker (`BAAI/bge-reranker-base`)**, and **Groq Llama 3.3 70B**.

---

## 📚 Key Guides & Documentation

- 📖 **[SETUP_GUIDE.md](SETUP_GUIDE.md)** — Step-by-step instructions for running the project after `git clone`.
- 🔗 **[LARAVEL_INTEGRATION_GUIDE.md](LARAVEL_INTEGRATION_GUIDE.md)** — Complete English integration guide & API reference for Laravel applications.

---

## ⚡ Quick Start (Post-Clone)

```bash
# 1. Clone repository & enter directory
git clone <repository_url>
cd rag-service

# 2. Create virtual environment & activate
python -m venv .venv
# On Windows:
.venv\Scripts\Activate.ps1
# On Linux / macOS:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env file with your Groq API Key
# (Copy from SETUP_GUIDE.md template)

# 5. Run test suite
python -m pytest tests/

# 6. Start the RAG Application & Dashboard
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🌐 Application Interfaces

- **Production Interactive Web UI:** [http://localhost:8000/](http://localhost:8000/)
- **OpenAPI Swagger Specs:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Endpoint:** [http://localhost:8000/health](http://localhost:8000/health)

---

## 🏗️ Architecture Overview

```text
rag-service/
├── app/
│   ├── api/                   # Router & HTTP Endpoints (/index-document, /search, /chat, /documents)
│   ├── config/                # Settings & Pydantic V2 Configuration Loader
│   ├── schemas/               # API Request & Response Schemas
│   ├── services/              # Logic Layer: Extractor, Normalizer, Embedder, Reranker, Vector DB, LLM
│   ├── ui/                    # FastHTML Production Web Dashboard & Dark Mode UI
│   └── main.py                # FastAPI Application & Route Mounting
├── tests/                     # Isolated Pytest Test Suite
├── .env                       # Environment Variables Configuration
├── requirements.txt           # Dependency Manifest
├── SETUP_GUIDE.md             # Git Clone Setup Instructions (Arabic/English)
└── LARAVEL_INTEGRATION_GUIDE.md # Laravel Integration Guide
```

# RAG Service Laravel Integration Guide

This guide provides a comprehensive step-by-step walkthrough for integrating the **Python RAG Service** (Enterprise FastHTML/FastAPI Knowledge Base) into a **Laravel application**.

---

## 📌 Table of Contents
1. [Architecture Overview](#1-architecture-overview)
2. [API Endpoints Reference](#2-api-endpoints-reference)
3. [Laravel Configuration](#3-laravel-configuration)
4. [Laravel RAG Service Implementation](#4-laravel-rag-service-implementation)
5. [Laravel Controller Examples](#5-laravel-controller-examples)
6. [Best Practices](#6-best-practices)

---

## 1. Architecture Overview

The Python RAG Service operates as a standalone microservice offering vector search, Arabic Unicode normalization, CrossEncoder reranking, and Llama 3.3 70B answer synthesis via Groq.

```
+-------------------+        HTTP (JSON / Multi-part)       +-----------------------+
|                   |  ===================================> |   Python RAG Service  |
|  Laravel Web App  |                                       |   (Port 8000 / FastAPI)|
|                   |  <=================================== |                       |
+-------------------+             JSON Responses            +-----------------------+
```

---

## 2. API Endpoints Reference

Base URL: `http://localhost:8000` (or your deployed RAG service URL).

### 1. `GET /health`
* **Description:** Health check for system components (Qdrant Vector DB, Embedding Model, Reranker Model, Groq LLM).
* **Response:**
```json
{
  "status": "healthy",
  "vector_db": { "status": "connected", "collections_count": 1 },
  "embedding": { "status": "ready", "model_name": "BAAI/bge-m3", "device": "cpu" },
  "reranker": { "status": "ready", "model_name": "BAAI/bge-reranker-base", "device": "cpu" },
  "llm": { "status": "configured", "model": "llama-3.3-70b-versatile" }
}
```

---

### 2. `POST /index-document`
* **Description:** Uploads, processes, chunks, embeds, and indexes a file (PDF, DOCX, TXT) into Qdrant and persistent storage.
* **Content-Type:** `multipart/form-data`
* **Form Parameters:**
  * `file` (File, Required): The document file (`.pdf`, `.docx`, `.txt`).
  * `title` (string, Optional): Custom title for the document.
  * `category` (string, Optional): Strategy category (`Policy`, `general`, `records`, `contract`). Default: `general`.
  * `tenant_id` (string, Optional): Multi-tenant partition ID. Default: `default`.
  * `tags` (string, Optional): Comma-separated tags (e.g. `contracts,hr`).
  * `document_id` / `article_id` (string, Optional): Custom unique ID (UUID generated if empty).
  * `status` (string, Optional): Initial status (`active` or `inactive`). Default: `active`.
* **Response:**
```json
{
  "document_id": "9c4e178e-7898-4586-b87e-050932999a4d",
  "article_id": "9c4e178e-7898-4586-b87e-050932999a4d",
  "title": "Esraa Kanat Employee - Contract",
  "category": "Policy",
  "tenant_id": "default",
  "chunks_count": 3,
  "status": "active"
}
```

---

### 3. `POST /reindex-document`
* **Description:** Re-uploads and replaces an existing document by `article_id` or `document_id`.
* **Content-Type:** `multipart/form-data`
* **Form Parameters:** Same as `/index-document`, with `article_id` specified.

---

### 4. `POST /chat`
* **Description:** RAG Question & Answering endpoint. Retrieves relevant chunks via Hybrid Vector Search + CrossEncoder Reranking and synthesizes an answer using **Llama 3.3 70B**.
* **Content-Type:** `application/json`
* **Request Body:**
```json
{
  "question": "كم هو اجر اسراء قناة بالساعة ضمن شركة البيرق",
  "tenant_id": "default",
  "category": "Policy",
  "limit": 5
}
```
* **Response:**
```json
{
  "question": "كم هو اجر اسراء قناة بالساعة ضمن شركة البيرق",
  "answer": "الإجابة: أجر اسراء قناة بالساعة هو 2.86 $، وأجر الوردية هو 20.00 $، والإجمالي للعقد هو 80.00 $.\nالمصدر: Esraa Kanat Employee | الفئة: Policy",
  "sources": [
    {
      "document_id": "9c4e178e-7898-4586-b87e-050932999a4d",
      "article_id": "9c4e178e-7898-4586-b87e-050932999a4d",
      "title": "Esraa Kanat Employee",
      "category": "Policy",
      "score": 0.952,
      "chunk_text": "ثانياً: التزامات الطرف الأول: 1. يلتزم الطرف الأول بدفع مبلغ ( 2.86 $ ) عن كل ساعة عمل فعلية..."
    }
  ]
}
```

---

### 5. `POST /search`
* **Description:** Semantic Hybrid Search endpoint returning ranked source chunks without generating LLM responses.
* **Content-Type:** `application/json`
* **Request Body:**
```json
{
  "query": "شروط مكافأة نهاية الخدمة",
  "tenant_id": "default",
  "limit": 10,
  "status_filter": "active"
}
```

---

### 6. `GET /documents`
* **Description:** Returns a list of all indexed documents from SQLite metadata DB.
* **Query Parameters:** `tenant_id` (optional), `category` (optional), `status` (optional).
* **Response:** Array of document metadata objects.

---

### 7. `POST /documents/{article_id}/status`
* **Description:** Updates the status (`active` or `inactive`) across Qdrant chunks and SQLite DB.
* **Request Body:** `{"status": "inactive"}`

---

### 8. `DELETE /documents/{article_id}`
* **Description:** Performs a **Cascade Delete** removing the document from Qdrant Vector DB, SQLite metadata DB, and disk storage (`storage/documents/`).

---

## 3. Laravel Configuration

### Step 1: Add environment variables to `.env`
```env
RAG_SERVICE_URL=http://127.0.0.1:8000
RAG_SERVICE_TIMEOUT=60
```

### Step 2: Add configuration to `config/services.php`
```php
'rag' => [
    'url' => env('RAG_SERVICE_URL', 'http://127.0.0.1:8000'),
    'timeout' => env('RAG_SERVICE_TIMEOUT', 60),
],
```

---

## 4. Laravel RAG Service Implementation

Create the service class `app/Services/RagService.php`:

```php
<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Http\UploadedFile;
use Exception;

class RagService
{
    protected string $baseUrl;
    protected int $timeout;

    public function __construct()
    {
        $this->baseUrl = rtrim(config('services.rag.url'), '/');
        $this->timeout = config('services.rag.timeout', 60);
    }

    /**
     * Check RAG Service System Health
     */
    public function checkHealth(): array
    {
        $response = Http::timeout(5)->get("{$this->baseUrl}/health");
        return $response->json();
    }

    /**
     * Upload and Index a Document File (PDF, DOCX, TXT)
     */
    public function indexDocument(
        UploadedFile $file,
        ?string $title = null,
        string $category = 'general',
        string $tenantId = 'default',
        ?string $tags = null,
        ?string $documentId = null
    ): array {
        $request = Http::timeout($this->timeout)
            ->attach(
                'file',
                file_get_contents($file->getRealPath()),
                $file->getClientOriginalName()
            );

        $params = [
            'category' => $category,
            'tenant_id' => $tenantId,
            'status' => 'active',
        ];

        if ($title) $params['title'] = $title;
        if ($tags) $params['tags'] = $tags;
        if ($documentId) $params['article_id'] = $documentId;

        $response = $request->post("{$this->baseUrl}/index-document", $params);

        if ($response->failed()) {
            throw new Exception("RAG Indexing Failed: " . $response->body());
        }

        return $response->json();
    }

    /**
     * Ask a Question via RAG (Groq Llama 3.3 70B Answer Synthesis)
     */
    public function askQuestion(
        string $question,
        string $tenantId = 'default',
        ?string $category = null,
        int $limit = 5
    ): array {
        $payload = [
            'question' => $question,
            'tenant_id' => $tenantId,
            'limit' => $limit,
        ];

        if ($category) {
            $payload['category'] = $category;
        }

        $response = Http::timeout($this->timeout)
            ->post("{$this->baseUrl}/chat", $payload);

        if ($response->failed()) {
            throw new Exception("RAG Chat Query Failed: " . $response->body());
        }

        return $response->json();
    }

    /**
     * Perform Semantic Vector Search for Sources
     */
    public function search(
        string $query,
        string $tenantId = 'default',
        int $limit = 5
    ): array {
        $response = Http::timeout($this->timeout)
            ->post("{$this->baseUrl}/search", [
                'query' => $query,
                'tenant_id' => $tenantId,
                'limit' => $limit,
                'status_filter' => 'active',
            ]);

        return $response->json();
    }

    /**
     * List Index Documents
     */
    public function listDocuments(string $tenantId = 'default'): array
    {
        $response = Http::timeout(10)
            ->get("{$this->baseUrl}/documents", [
                'tenant_id' => $tenantId
            ]);

        return $response->json();
    }

    /**
     * Toggle Document Status (active/inactive)
     */
    public function updateDocumentStatus(string $articleId, string $status): array
    {
        $response = Http::timeout(10)
            ->post("{$this->baseUrl}/documents/{$articleId}/status", [
                'status' => $status
            ]);

        return $response->json();
    }

    /**
     * Cascade Delete Document from Vector DB, Metadata DB, and Disk Storage
     */
    public function deleteDocument(string $articleId): bool
    {
        $response = Http::timeout(15)
            ->delete("{$this->baseUrl}/documents/{$articleId}");

        return $response->successful();
    }
}
```

---

## 5. Laravel Controller Examples

Create a controller `app/Http/Controllers/DocumentRagController.php`:

```php
<?php

namespace App\Http\Controllers;

use App\Services\RagService;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;

class DocumentRagController extends Controller
{
    protected RagService $ragService;

    public function __construct(RagService $ragService)
    {
        $this->ragService = $ragService;
    }

    /**
     * Upload and Index Document File
     */
    public function upload(Request $request): JsonResponse
    {
        $request->validate([
            'file' => 'required|file|mimes:pdf,docx,txt|max:20480',
            'title' => 'nullable|string',
            'category' => 'nullable|string',
            'tags' => 'nullable|string',
        ]);

        try {
            $result = $this->ragService->indexDocument(
                file: $request->file('file'),
                title: $request->input('title'),
                category: $request->input('category', 'Policy'),
                tenantId: auth()->user()->tenant_id ?? 'default',
                tags: $request->input('tags')
            );

            return response()->json([
                'success' => true,
                'message' => 'Document indexed successfully!',
                'data' => $result
            ]);
        } catch (\Exception $e) {
            return response()->json([
                'success' => false,
                'message' => $e->getMessage()
            ], 500);
        }
    }

    /**
     * RAG Chat Endpoint (Ask Question)
     */
    public function chat(Request $request): JsonResponse
    {
        $request->validate([
            'question' => 'required|string|min:3',
            'category' => 'nullable|string',
        ]);

        try {
            $response = $this->ragService->askQuestion(
                question: $request->input('question'),
                tenantId: auth()->user()->tenant_id ?? 'default',
                category: $request->input('category')
            );

            return response()->json([
                'success' => true,
                'answer' => $response['answer'],
                'sources' => $response['sources'] ?? []
            ]);
        } catch (\Exception $e) {
            return response()->json([
                'success' => false,
                'message' => $e->getMessage()
            ], 500);
        }
    }

    /**
     * Delete Document
     */
    public function destroy(string $id): JsonResponse
    {
        try {
            $deleted = $this->ragService->deleteDocument($id);

            return response()->json([
                'success' => $deleted,
                'message' => $deleted ? 'Document deleted successfully' : 'Failed to delete document'
            ]);
        } catch (\Exception $e) {
            return response()->json(['success' => false, 'message' => $e->getMessage()], 500);
        }
    }
}
```

---

## 6. Best Practices

1. **Timeout Settings:** Since PDF extraction, embedding generation, and Llama 3.3 70B synthesis require several seconds, set `RAG_SERVICE_TIMEOUT` to **60 seconds or higher**.
2. **Asynchronous Background Processing:** For large PDF uploads (>10 MB), dispatch a Laravel Queue Job to process document indexing in the background.
3. **Multi-Tenancy Isolation:** Always pass `tenant_id` from your Laravel user session (`auth()->user()->tenant_id`) to ensure strict tenant data segregation.

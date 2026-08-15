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

### Authentication

Every endpoint except `GET /health` requires a service-level API key on every request:

```
X-API-Key: <RAG_SERVICE_API_KEY>
```

Requests missing the header, or sending the wrong value, get `401 Unauthorized`:
```json
{ "detail": "Invalid or missing API key." }
```

The key is a shared secret between your Laravel backend and this service — it identifies *the calling application*, not an individual end user. Keep it server-side only (never ship it to a browser/mobile client); if your own app needs per-user permissions, enforce those in Laravel before calling the RAG service. Set the same value on both sides:
* RAG service: `RAG_SERVICE_API_KEY` in `rag-service/.env`
* Laravel: `RAG_SERVICE_API_KEY` in Laravel's `.env` (see [Section 3](#3-laravel-configuration))

---

### 1. `GET /health`
* **Auth:** none required.
* **Description:** Health check for system components (Qdrant Vector DB, Embedding Model, Groq LLM).
* **Response:**
```json
{
  "status": "healthy",
  "qdrant": { "status": "connected", "mode": "local", "path": "./qdrant_storage", "total_documents_indexed": 42 },
  "embedding_model": { "status": "ready", "model_name": "BAAI/bge-m3", "device": "cpu" },
  "llm_provider": { "status": "configured", "model": "llama-3.3-70b-versatile" }
}
```

---

### 2. `POST /index-document` — ingest a new document

This is the endpoint your client calls the moment a user finishes uploading a file. **rag-service never becomes the source of truth for the file** — Laravel keeps owning storage/access; this call just hands over a copy so the RAG index can be built. Use the *same ID* your Laravel `documents` table uses (as `article_id`) so the two systems stay linked for the whole lifecycle (reindex on edit, delete on delete — see below).

* **Content-Type:** `multipart/form-data`
* **Form Parameters:**
  * `file` (File, **Required**): The document file. Only `.pdf`, `.docx`, `.txt` are accepted — anything else gets `400 Bad Request`.
  * `title` (string, Optional): Display title. Defaults to the filename.
  * `category` (string, Optional): Chunking/strategy category (`Policy`, `general`, `records`, `contract`). Default: `general`.
  * `tenant_id` (string, Optional): Multi-tenant partition ID. Default: `default`.
  * `tags` (string, Optional): Comma-separated tags (e.g. `contracts,hr`).
  * `article_id` / `document_id` (string, **Strongly recommended**): Pass your Laravel document's own primary key/UUID here. If omitted, rag-service generates its own UUID and hands it back — you'd then have to store *that* ID on your side to reference the document later, which is easy to lose track of. Passing your own ID keeps both systems using one identifier.
  * `status` (string, Optional): `active` or `inactive`. Inactive documents are indexed but excluded from `/search` and `/chat` results. Default: `active`.
* **Response — `201 Created`:**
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
* **Error responses:**
  * `400` — unsupported file extension, or the file produced no extractable/chunkable text (e.g. a blank scanned PDF).
  * `401` — missing/invalid `X-API-Key`.
  * `500` — extraction, embedding, or vector DB failure; `detail` includes the underlying error message.
* **Processing is synchronous.** The response only comes back once text extraction (including OCR fallback for scanned PDFs), chunking, embedding, and the vector DB write have all finished — this can take several seconds for a large or scanned PDF, and there's currently no background job/queue on the rag-service side. Set your Laravel HTTP client timeout to at least 60s (see [Best Practices](#6-best-practices)), and if you expect large files regularly, dispatch the call from a Laravel queue job so it doesn't block a web request.

---

### 3. `POST /reindex-document` — update an already-ingested document

Call this whenever the user replaces/edits a file that was previously indexed. It deletes the old vectors for that `article_id` and re-runs the full ingestion pipeline against the new file — same form parameters as `/index-document`, but `article_id` (or `document_id`) is **required** so rag-service knows which existing entry to replace.

* **Content-Type:** `multipart/form-data`
* **Form Parameters:** identical to `/index-document`; omitting `article_id`/`document_id` returns `400 Bad Request`.
* **Response — `200 OK`:** same shape as `/index-document`'s response.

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
* **Description:** Returns a list of all indexed documents from the SQLite metadata DB — useful for an admin/debug view of what's currently in the index, not as your primary document listing (Laravel's own DB stays authoritative for that).
* **Query Parameters:** `tenant_id` (optional), `category` (optional), `doc_status` (optional, values `active`/`inactive`).
* **Response:** Array of document metadata objects (`article_id, title, category, tenant_id, document_type, chunk_count, status, created_at, updated_at`, plus internal storage paths).

---

### 7. `GET /documents/{article_id}`
* **Description:** Fetches one indexed document's metadata plus its extracted Markdown content (`content_markdown`). Useful for debugging what the index actually captured from a file — not intended as the endpoint your end users read documents through.
* **Response:** `404` if `article_id` isn't indexed.

---

### 8. `PATCH /toggle-status`
* **Description:** Flips a document's `active`/`inactive` flag across both Qdrant and SQLite, without touching its content. Inactive documents stay indexed but are excluded from `/search` and `/chat`. Use this if a user unpublishes a document without deleting it.
* **Content-Type:** `application/json`
* **Request Body:**
```json
{ "article_id": "9c4e178e-7898-4586-b87e-050932999a4d", "status": "inactive", "tenant_id": "default" }
```

---

### 9. `POST /delete-document` — remove from the index

Call this when the user deletes the document on the Laravel side, to keep the index from serving content that no longer exists in your system of record. Performs a cascade delete: Qdrant vectors, the SQLite metadata row, and the on-disk copy under `storage/documents/<article_id>/`.

* **Content-Type:** `application/json`
* **Request Body:**
```json
{ "document_id": "9c4e178e-7898-4586-b87e-050932999a4d", "tenant_id": "default" }
```
* **Response — `200 OK`:** `{ "document_id": "...", "status": "deleted" }`

---

## 3. Laravel Configuration

### Step 1: Add environment variables to `.env`
```env
RAG_SERVICE_URL=http://127.0.0.1:8000
RAG_SERVICE_TIMEOUT=60
RAG_SERVICE_API_KEY=
```
Set `RAG_SERVICE_API_KEY` to the **same value** as `RAG_SERVICE_API_KEY` in rag-service's own `.env` — it's a shared secret between the two backends, not something end users see.

### Step 2: Add configuration to `config/services.php`
```php
'rag' => [
    'url' => env('RAG_SERVICE_URL', 'http://127.0.0.1:8000'),
    'timeout' => env('RAG_SERVICE_TIMEOUT', 60),
    'api_key' => env('RAG_SERVICE_API_KEY'),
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
    protected ?string $apiKey;

    public function __construct()
    {
        $this->baseUrl = rtrim(config('services.rag.url'), '/');
        $this->timeout = config('services.rag.timeout', 60);
        $this->apiKey = config('services.rag.api_key');
    }

    /**
     * Base HTTP client with the shared-secret auth header attached.
     * /health is the only endpoint that doesn't require this.
     */
    protected function client(int $timeout): \Illuminate\Http\Client\PendingRequest
    {
        return Http::timeout($timeout)->withHeaders([
            'X-API-Key' => $this->apiKey,
        ]);
    }

    /**
     * Check RAG Service System Health (no auth required)
     */
    public function checkHealth(): array
    {
        $response = Http::timeout(5)->get("{$this->baseUrl}/health");
        return $response->json();
    }

    /**
     * Ingest a new document: upload + extract + chunk + embed + index.
     * Pass your Laravel document's own ID as $documentId so both systems
     * share one identifier — you'll need it for reindexDocument()/deleteDocument().
     */
    public function indexDocument(
        UploadedFile $file,
        string $documentId,
        ?string $title = null,
        string $category = 'general',
        string $tenantId = 'default',
        ?string $tags = null
    ): array {
        $request = $this->client($this->timeout)
            ->attach(
                'file',
                file_get_contents($file->getRealPath()),
                $file->getClientOriginalName()
            );

        $params = [
            'category' => $category,
            'tenant_id' => $tenantId,
            'status' => 'active',
            'article_id' => $documentId,
        ];

        if ($title) $params['title'] = $title;
        if ($tags) $params['tags'] = $tags;

        $response = $request->post("{$this->baseUrl}/index-document", $params);

        if ($response->failed()) {
            throw new Exception("RAG Indexing Failed: " . $response->body());
        }

        return $response->json();
    }

    /**
     * Re-index an existing document after the user replaces/edits the file.
     */
    public function reindexDocument(
        UploadedFile $file,
        string $documentId,
        ?string $title = null,
        string $category = 'general',
        string $tenantId = 'default',
        ?string $tags = null
    ): array {
        $request = $this->client($this->timeout)
            ->attach(
                'file',
                file_get_contents($file->getRealPath()),
                $file->getClientOriginalName()
            );

        $params = [
            'category' => $category,
            'tenant_id' => $tenantId,
            'status' => 'active',
            'article_id' => $documentId,
        ];

        if ($title) $params['title'] = $title;
        if ($tags) $params['tags'] = $tags;

        $response = $request->post("{$this->baseUrl}/reindex-document", $params);

        if ($response->failed()) {
            throw new Exception("RAG Reindexing Failed: " . $response->body());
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

        $response = $this->client($this->timeout)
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
        $response = $this->client($this->timeout)
            ->post("{$this->baseUrl}/search", [
                'query' => $query,
                'tenant_id' => $tenantId,
                'limit' => $limit,
                'status_filter' => 'active',
            ]);

        return $response->json();
    }

    /**
     * List Indexed Documents (index-side view, not your primary document listing)
     */
    public function listDocuments(string $tenantId = 'default'): array
    {
        $response = $this->client(10)
            ->get("{$this->baseUrl}/documents", [
                'tenant_id' => $tenantId
            ]);

        return $response->json();
    }

    /**
     * Toggle Document Status (active/inactive) without deleting it
     */
    public function updateDocumentStatus(string $articleId, string $status, string $tenantId = 'default'): array
    {
        $response = $this->client(10)
            ->patch("{$this->baseUrl}/toggle-status", [
                'article_id' => $articleId,
                'status' => $status,
                'tenant_id' => $tenantId,
            ]);

        return $response->json();
    }

    /**
     * Cascade Delete Document from Vector DB, Metadata DB, and Disk Storage.
     * Call this when the document is deleted on the Laravel side too, so the
     * index doesn't keep serving content that no longer exists in your system.
     */
    public function deleteDocument(string $articleId, string $tenantId = 'default'): bool
    {
        $response = $this->client(15)
            ->post("{$this->baseUrl}/delete-document", [
                'document_id' => $articleId,
                'tenant_id' => $tenantId,
            ]);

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
use App\Models\Document;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Storage;

class DocumentRagController extends Controller
{
    protected RagService $ragService;

    public function __construct(RagService $ragService)
    {
        $this->ragService = $ragService;
    }

    /**
     * Upload a Document
     *
     * Laravel owns storage and read access: the file is saved to Laravel's own
     * disk and a `documents` row is created first — that row is what users see
     * and download. The RAG service only gets a copy so it can index the file
     * for AI search/chat; if indexing fails, the user's upload has still
     * succeeded and can be retried later (e.g. from a queued job).
     */
    public function upload(Request $request): JsonResponse
    {
        $request->validate([
            'file' => 'required|file|mimes:pdf,docx,txt|max:20480',
            'title' => 'nullable|string',
            'category' => 'nullable|string',
            'tags' => 'nullable|string',
        ]);

        $file = $request->file('file');
        $tenantId = auth()->user()->tenant_id ?? 'default';

        // 1. Laravel is the source of truth for the file itself.
        $path = $file->store('documents/' . $tenantId, 'local');

        $document = Document::create([
            'user_id' => auth()->id(),
            'tenant_id' => $tenantId,
            'title' => $request->input('title') ?? $file->getClientOriginalName(),
            'category' => $request->input('category', 'general'),
            'path' => $path,
            'index_status' => 'pending',
        ]);

        // 2. Push a copy to rag-service purely for AI indexing. Use the
        //    Laravel document's own ID so both systems reference the same document.
        try {
            $result = $this->ragService->indexDocument(
                file: $file,
                documentId: (string) $document->id,
                title: $document->title,
                category: $document->category,
                tenantId: $tenantId,
                tags: $request->input('tags')
            );

            $document->update([
                'index_status' => 'indexed',
                'chunks_count' => $result['chunks_count'],
            ]);
        } catch (\Exception $e) {
            // File is safely stored either way — just flag indexing as failed
            // so it can be retried without re-asking the user to re-upload.
            $document->update(['index_status' => 'failed']);
        }

        return response()->json([
            'success' => true,
            'message' => 'Document uploaded successfully!',
            'data' => $document
        ]);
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
     *
     * Laravel is the source of truth: delete the local `documents` row/file
     * first, then remove it from the RAG index so it stops surfacing in
     * search/chat. If the index-side call fails, the user-facing delete has
     * still succeeded — log it and let a retry/cleanup job catch it later.
     */
    public function destroy(string $id): JsonResponse
    {
        $document = Document::findOrFail($id);
        $tenantId = $document->tenant_id;

        Storage::disk('local')->delete($document->path);
        $document->delete();

        try {
            $this->ragService->deleteDocument($id, $tenantId);
        } catch (\Exception $e) {
            \Log::warning("Failed to remove document {$id} from RAG index: {$e->getMessage()}");
        }

        return response()->json([
            'success' => true,
            'message' => 'Document deleted successfully'
        ]);
    }
}
```

---

## 6. Best Practices

1. **Timeout Settings:** Since PDF extraction, embedding generation, and Llama 3.3 70B synthesis require several seconds, set `RAG_SERVICE_TIMEOUT` to **60 seconds or higher**.
2. **Asynchronous Background Processing:** For large PDF uploads (>10 MB), dispatch a Laravel Queue Job to process document indexing in the background. `/index-document` and `/reindex-document` are fully synchronous on the rag-service side (no job queue there), so the calling request blocks until extraction + embedding finish either way.
3. **Multi-Tenancy Isolation:** Always pass `tenant_id` from your Laravel user session (`auth()->user()->tenant_id`) to ensure strict tenant data segregation.
4. **Keep the RAG service API key secret:** `RAG_SERVICE_API_KEY` authenticates your Laravel *backend* to rag-service — never expose it to a browser/mobile client or commit it to version control. It travels as the `X-API-Key` header on every call except `/health`.
5. **Keep the two systems in sync:** Laravel owns the document; rag-service only owns the index. On every lifecycle event, call the matching endpoint so the index doesn't drift from what users actually see:
   * created → `POST /index-document`
   * file replaced/edited → `POST /reindex-document`
   * unpublished (kept, hidden from search) → `PATCH /toggle-status`
   * deleted → `POST /delete-document`
6. **Don't let indexing failures block uploads/deletes:** as shown in `upload()`/`destroy()` above, treat the rag-service call as best-effort relative to the primary Laravel operation, and track `index_status` on your `documents` table so failed syncs can be retried.

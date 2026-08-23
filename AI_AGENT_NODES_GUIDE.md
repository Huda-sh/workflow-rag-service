# RAG Service API — AI Generator & AI Classification Nodes
## Contract Specification Guide for Laravel Integration

This document defines the exact contract specification for the two AI workflow endpoints implemented in the RAG Service for integration with Laravel.

---

## 📋 Shared Conventions

- **Base URL**: `RAG_SERVICE_URL` (Laravel env), e.g. `http://127.0.0.1:8000`.
- **Auth Header**: `X-API-Key: <RAG_SERVICE_API_KEY>` on every request.
  - Enforced on every endpoint. Invalid or missing keys return `HTTP 401 Unauthorized`:
    ```json
    { "detail": "Invalid or missing API key." }
    ```
- **Timeout**: Laravel calls with `RAG_SERVICE_TIMEOUT` (default 60s).
- **Field Naming**: `snake_case` in JSON body (`tenant_id`, `article_ids`, `documents_used`, `confidence`).
- **`tenant_id`**: Always present, server-set by Laravel from the authenticated user. Document grounding is scoped strictly to this tenant.
- **Error Contract**: On hard failure, returns a non-2xx status code with a JSON body containing `detail` (a human-readable string).
- **Soft Failures**: When LLM calls fail on otherwise valid requests, returns `HTTP 200` with `success: false` and `provider: "fallback"` (or `classification: null`).

---

## 1. AI Generator — Text Generation

Backs the `ai-generator` workflow node: user writes a prompt, optionally picks knowledge-base documents and a tone; the node writes the generated text to a workflow variable.

### Endpoint
```http
POST /api/v1/ai/generate
```

### Request Payload
```json
{
  "prompt": "Write a friendly follow-up email about ...",
  "tenant_id": "42",
  "tone": "friendly"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `prompt` | string | yes | Prompt string to generate content from |
| `tenant_id` | string | yes | Server-set tenant ID. Scope document grounding to this tenant only. |
| `tone` | string | no | Free-text communication tone (e.g. `"friendly"`, `"professional"`). |

### Response — Success (HTTP 200)
```json
{
  "success": true,
  "content": "Hi there, following up on...",
  "provider": "groq",
  "documents_used": ["1", "2"]
}
```

| Field | Type | Notes |
|---|---|---|
| `success` | bool | `true` for a normal completion. |
| `content` | string | The generated text. Output written to the node's variable. |
| `provider` | string | Which LLM/provider actually produced the content (e.g. `groq`, `openai`); uses `"fallback"` on soft failure. |
| `documents_used` | array | IDs of documents actually used for grounding. |

### Response — Soft Failure (HTTP 200)
```json
{
  "success": false,
  "content": "",
  "provider": "fallback",
  "error": "LLM provider error message"
}
```

### Response — Hard Failure (non-2xx)
```json
{
  "detail": "tenant_id is required"
}
```

---

## 2. AI Classification — Text Classification

Backs the `ai-classification` workflow node: user provides text and a list of classification options (categories); the node writes the chosen category (and its confidence) to workflow variables.

### Endpoint
```http
POST /api/v1/ai/classify
```

### Request Payload
```json
{
  "text": "I'd like a refund for my last order, it arrived damaged.",
  "categories": ["billing", "shipping", "product_defect", "general_inquiry"],
  "tenant_id": "42"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `text` | string | yes | Template-rendered text to classify. |
| `categories` | array of strings | yes | Fixed set of classification options (at least 2 required). RAG classifies into exactly one of these. |
| `tenant_id` | string | no | Optional tenant ID. |

### Response — Success (HTTP 200)
```json
{
  "success": true,
  "classification": "shipping",
  "confidence": 0.87
}
```

| Field | Type | Notes |
|---|---|---|
| `success` | bool | `true` for a normal completion. |
| `classification` | string | Exactly one of the `categories` values sent in the request. |
| `confidence` | number | 0–1 float, RAG's confidence score in the chosen classification. |

### Response — Soft Failure (HTTP 200)
```json
{
  "success": false,
  "classification": null,
  "confidence": 0.0,
  "error": "Unable to classify: no matching category"
}
```

### Response — Hard Failure (non-2xx)
```json
{
  "detail": "categories must contain at least 2 values"
}
```

---

## 💻 cURL Testing Examples

### 1. Test AI Text Generation (`POST /api/v1/ai/generate`)
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/ai/generate" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: rx6-yodMKt4as2phRJGxU9x5CKJAcRZXxLv2Mw1dReo" \
     -d '{
       "prompt": "Write a friendly follow-up email about the order status.",
       "tenant_id": "42",
       "tone": "friendly"
     }'
```

### 2. Test AI Text Classification (`POST /api/v1/ai/classify`)
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/ai/classify" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: rx6-yodMKt4as2phRJGxU9x5CKJAcRZXxLv2Mw1dReo" \
     -d '{
       "text": "I would like a refund for my damaged shipment.",
       "categories": ["billing", "shipping", "product_defect", "general_inquiry"],
       "tenant_id": "42"
     }'
```

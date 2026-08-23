# ⚡ AI Workflow Nodes — API Reference

> **Base URL**: `http://127.0.0.1:8000`  
> **Auth Header**: `X-API-Key: <RAG_SERVICE_API_KEY>`  
> **Content-Type**: `application/json`

---

## 1️⃣ AI Generator — Text Generation

**Endpoint**: `POST /api/v1/ai/generate`

Generates structured text content based on a user prompt, optional tenant ID, communication tone, and document grounding.

### 📥 Request Body

```json
{
  "prompt": "Write a friendly follow-up email about order status.",
  "tenant_id": "42",
  "tone": "friendly",
  "article_ids": ["doc_101"]
}
```

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `prompt` | `string` | **Yes** | Text prompt to generate content from |
| `tenant_id` | `string` | **Yes** | Server-set tenant partition ID |
| `tone` | `string` | No | Communication tone e.g. `friendly`, `professional`, `urgent` |
| `article_ids` | `array` | No | Optional document IDs for Knowledge Base grounding |

---

### 📤 Response Payloads

#### ✅ `200 OK` — Success
```json
{
  "success": true,
  "content": "Hi there! Just following up regarding your order...",
  "provider": "groq",
  "documents_used": ["doc_101"]
}
```

#### ⚠️ `200 OK` — Soft Failure (LLM Provider Error)
```json
{
  "success": false,
  "content": "",
  "provider": "fallback",
  "documents_used": [],
  "error": "LLM provider error: Connection timed out"
}
```

#### ❌ `400 Bad Request` — Hard Failure (Validation Error)
```json
{
  "detail": "tenant_id is required"
}
```

---

## 2️⃣ AI Classification — Text Classification

**Endpoint**: `POST /api/v1/ai/classify`

Classifies input text into **exactly one** category from a provided list and calculates a confidence score.

### 📥 Request Body

```json
{
  "text": "I would like a refund for my damaged shipment.",
  "categories": ["billing", "shipping", "product_defect", "general_inquiry"],
  "tenant_id": "42"
}
```

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `text` | `string` | **Yes** | Text to classify |
| `categories` | `array` | **Yes** | Allowed category options (**at least 2 items required**) |
| `tenant_id` | `string` | No | Optional tenant partition ID |

---

### 📤 Response Payloads

#### ✅ `200 OK` — Success
```json
{
  "success": true,
  "classification": "shipping",
  "confidence": 0.87
}
```

#### ⚠️ `200 OK` — Soft Failure (Unable to Classify)
```json
{
  "success": false,
  "classification": null,
  "confidence": 0.0,
  "error": "Unable to classify: no matching category"
}
```

#### ❌ `400 Bad Request` — Hard Failure (Validation Error)
```json
{
  "detail": "categories must contain at least 2 values"
}
```

---

## 🔒 Authentication Error

#### ❌ `401 Unauthorized` — Missing or Invalid API Key
```json
{
  "detail": "Invalid or missing API key."
}
```

---

## 🚀 cURL Test Commands

### 1. Test Text Generator
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/ai/generate" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: rx6-yodMKt4as2phRJGxU9x5CKJAcRZXxLv2Mw1dReo" \
     -d '{
       "prompt": "Write a polite status update email.",
       "tenant_id": "42",
       "tone": "friendly"
     }'
```

### 2. Test Text Classifier
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/ai/classify" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: rx6-yodMKt4as2phRJGxU9x5CKJAcRZXxLv2Mw1dReo" \
     -d '{
       "text": "My package has not arrived yet.",
       "categories": ["billing", "shipping", "general_inquiry"],
       "tenant_id": "42"
     }'
```

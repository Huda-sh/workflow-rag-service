# الدليل الشامل لمعمارية ومعالجات خدمة الـ RAG المستقلة (Multi-Category KB RAG Microservice Guide)

توضح هذه الوثيقة المعمارية الهندسية الكاملة، والمكتبات والتقنيات المستخدمة، وطبقات المعالجة (Processing Layers) المطبقة في ميكروسيرفيس بايثون لتوليد واسترجاع المعرفة متعددة الفئات (Knowledge Base Module: FAQ, Policy, Procedure, Troubleshooting guide, Tables).

---

## 1. المعمارية العامة ومخطط معالجة الفئات (System Architecture Diagram)

```text
المستند المرفوع (PDF / DOCX / TXT) + Metadata (category, status, tenant_id, tags)
  │
  ▼
[1] Extraction Layer (extractor.py)
  ├── PDF: pdfplumber -> density check -> opendataloader-pdf OCR fallback
  ├── DOCX: iter_block_items (Paragraph & Table order preservation) + styles Heading 1/2/3 + Headers/Footers
  └── Unified Post-Extraction Cleaning & Validation Report
  │
  ▼
[2] Strategy Dispatcher Chunking (chunker.py + strategy_registry.py)
  ├── FAQ / Troubleshooting: QAPairStrategy (Question + Answer unit, zero mid-split)
  ├── Policy / Procedure: HeadingBasedStrategy (## / ### heading_path injection + recursive section token split)
  └── Table / Record: RecordLevelStrategy (1 Row = 1 Chunk + Header)
  │
  ▼
[3] Vector DB Storage & Payload Schema (vector_db.py)
  ├── Schema Payload: chunk_id, article_id, title, category, tags, status, tenant_id, heading_path, etc.
  └── Qdrant Payload Indexes: status, category, tenant_id, tags
  │
  ▼
[4] Retrieval, Active Filtering & Intent Boosting (vector_db.py & endpoints.py)
  ├── Server-Side Query Filter: status == "active"
  ├── Category Query Intent Classifier (IntentClassifier) & Score Boosting
  └── Hybrid Search (Dense Vectors + BM25) + Reranker (CrossEncoder)
  │
  ▼
[5] Generation & Validation Layer (generation_service.py)
  ├── Citation Requirement (Title & Category)
  ├── Post-Generation Hallucination Guard (Name & Number Verification)
  └── Low-Confidence Uncertainty Notice (top_score < RERANKER_CONFIDENCE_THRESHOLD)
```

---

## 2. التقنيات والمكتبات المستخدمة (Used Stack & Libraries)

### 🔹 Core & API Layer
- **`fastapi` & `uvicorn`**: بناء API عالي السرعة غير متزامن.
- **`pydantic-settings`**: إدارة الإعدادات وعتبات الكثافة وحجم التجزئة في `.env`.

### 🔹 Extraction Layer (استخراج المستندات)
- **`pdfplumber` & `pypdf`**: محركات استخراج النصوص والجداول من الـ PDF.
- **`opendataloader-pdf`**: وضع OCR الهجين للمستندات الممسوحة ضوئياً عند انخفاض كثافة النص.
- **`python-docx` (`iter_block_items`)**: استخراج الترتيب الحقيقي للفقرات والجداول وترويسات الترويسة والهامش وتوثيق مستويات العناوين.

### 🔹 Embedding & AI Models Layer
- **`Alibaba-NLP/gte-multilingual-base`**: النموذج الافتراضي لتوليد المتجهات (768 Dimensions).
- **`BAAI/bge-reranker-v2-m3`**: نموذج إعادة الترتيب المتقدم (`CrossEncoder`).

### 🔹 Retrieval & Storage Layer
- **`qdrant-client`**: قاعدة بيانات المتجهات المجهزة بـ Payload schema متعدد الفئات وفهرسة `status`, `category`, `tenant_id`, `tags`.

---

## 3. الواجهات البرمجية والتكامل (API Endpoints)

| الـ Endpoint | نوع الطلب | الوظيفة |
| :--- | :--- | :--- |
| **`/health`** | `GET` | فحص صحة الخدمة، اتصال Qdrant، نموذج الـ Embeddings، الـ Reranker، والـ LLM. |
| **`/index-document`** | `POST` | رفع وفهرسة المستند مع تحديد `category`, `status`, `article_id`, `tenant_id`, `tags`. |
| **`/reindex-document`** | `POST` | إعادة تجزئة وفهرسة المقال واستبدال القطع القديمة بحسب `article_id`. |
| **`/toggle-status`** | `PATCH` | تعديل حالة المقال (`active` / `inactive`) بـ `set_payload` دون الحاجة لإعادة الفهرسة. |
| **`/delete-document`** | `POST` | حذف جميع قطع المقال بحسب `document_id` / `article_id`. |
| **`/search`** | `POST` | البحث الهجين المفلتر بسيرفر Qdrant (`status == active`) والمعزز بنية الفئة وإعادة الترتيب. |
| **`/chat`** | `POST` | استرجاع الأجزاء الفعالة وتوليد الإجابة الموثقة بـ Title و Category ومفحوصة ضد الهلوسة. |

---

## 4. السكريبتات وأدوات الترحيل (Migration Script)

لتنفيذ الترحيل لمرة واحدة على المقالات المفهرسة سابقاً وإعادة تجزئتها بالاستراتيجيات الجديدة:

```powershell
python scripts/migrate_chunking.py
```
يقوم السكريبت بجلب المقالات، وتطبيق `strategy_registry.chunk_document` بحسب الفئة، وإعادة التخزين بـ Qdrant وطباعة تقرير مقارنة قبل وبعد التجزئة لكل مقال.

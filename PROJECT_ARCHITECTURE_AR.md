# نظرة عامة على مشروع RAG Service

هذا الملف يشرح البنية العامة للمشروع كما هي في الكود الفعلي، مع التركيز على طبقات الـ API، خط أنابيب RAG، التخزين، والتشغيل.

## 1) ما هو المشروع

المشروع عبارة عن خدمة Python FastAPI تعمل كمحرك RAG مستقل لفهرسة المستندات والبحث فيها ثم توليد إجابات أو مسودات workflows اعتماداً على المحتوى المفهرس.

الخدمة تدعم:

- رفع مستندات PDF و DOCX و TXT.
- استخراج النص وتحويله إلى Markdown.
- تقطيع المحتوى إلى chunks بحسب الفئة.
- توليد embeddings عبر Jina AI.
- تخزين المتجهات في Qdrant.
- البحث الهجين مع reranking.
- توليد إجابات عبر Groq.
- توليد workflow JSON عبر AI Workflow Compiler.

## 2) البنية العامة للمشروع

الهيكل الرئيسي في المستودع ينقسم إلى هذه الطبقات:

- `app/main.py`: نقطة تشغيل FastAPI، وتهيئة CORS، وwarmup عند startup.
- `app/api/`: تعريف الـ routes والـ dependencies الخاصة بالمصادقة.
- `app/schemas/`: نماذج Pydantic الخاصة بالطلبات والاستجابات.
- `app/services/`: الطبقة التنفيذية الأساسية.
- `storage/`: التخزين المحلي الدائم للمستندات والـ metadata.
- `qdrant_storage/`: تخزين Qdrant المحلي عندما يكون mode = local.
- `tests/`: الاختبارات.

## 3) طبقة الـ API

الـ routes المعرفة فعلياً في الكود هي:

- `GET /`
- `GET /workflow`
- `GET /health`
- `GET /documents`
- `GET /documents/{article_id}`
- `POST /index-document`
- `POST /reindex-document`
- `PATCH /toggle-status`
- `POST /delete-document`
- `POST /search`
- `POST /chat`
- `POST /api/v1/ai/workflows/generate`
- `POST /generate-workflow`

كل هذه الـ routes موجودة في `app/api/endpoints.py`، ويتم تضمينها من `app/main.py` عبر `app.include_router(api_router)`.

## 4) خط أنابيب RAG عند رفع مستند

المسار الفعلي عند رفع المستند هو:

1. استقبال الملف كـ `multipart/form-data`.
2. التحقق من الامتداد: `pdf`, `docx`, `txt` فقط.
3. استخراج النص من الملف عبر `DocumentProcessor.extract_text(...)`.
4. تقطيع النص عبر `strategy_registry.chunk_document(...)` بحسب `category`.
5. توليد embeddings للـ chunks عبر `EmbeddingService`.
6. التأكد من وجود collection في Qdrant عبر `ensure_collection(...)`.
7. upsert للـ chunks والمتجهات إلى Qdrant.
8. حفظ نسخة المستند وملف `content.md` وملف `metadata.json` على القرص.
9. حفظ سجل metadata في SQLite.

### الاستخراج

استخراج المستندات يتم من `app/services/extractor.py`:

- PDF: `pdfplumber` أولاً.
- إذا فشل أو كانت كثافة النص منخفضة: fallback إلى `pypdf`.
- إذا بقيت الكثافة منخفضة جداً: fallback إلى `opendataloader-pdf` OCR.
- DOCX: قراءة block-by-block مع الحفاظ على ترتيب الفقرات والجداول.
- TXT: decode ثم تنظيف النص.

### التقطيع

الـ chunking يعتمد على الفئة:

- `faq` و `troubleshooting guide` و `troubleshooting` تستخدم Q&A strategy.
- `policy` و `procedure` تستخدم heading-aware strategy.
- `table` و `record` و `grade` تستخدم record-level strategy.
- باقي الفئات تستخدم default sliding-window strategy.

القيم الافتراضية الفعلية في الـ strategies العامة هي:

- `MAX_SECTION_TOKENS = 500`
- `CHUNK_OVERLAP_PERCENT = 0.15`

وهذا يعني أن الحد الأقصى الافتراضي في الـ chunking العام هو `2000` حرف تقريباً، مع overlap افتراضي `300` حرف.

## 5) الاسترجاع والبحث

البحث في الخدمة مبني على hybrid retrieval داخل Qdrant:

- query vector من embedding للنص.
- search مبدئي بالمتجهات.
- search نصي إضافي على `chunk_text`.
- دمج النتائج.
- boosting للفئة المتوقعة عبر `IntentClassifier`.
- reranking عبر Jina reranker.

في `POST /search` يتم إرجاع النتائج النهائية فقط.
في `POST /chat` يتم استعمال نفس الاسترجاع ثم توليد إجابة نهائية عبر Groq.

## 6) قاعدة المتجهات Qdrant

الخدمة تستخدم collection واحداً فقط اسمُه `knowledge_base`، وليس collection منفصلاً لكل tenant.

الـ multi-tenancy يتم عبر payload field اسمه `tenant_id` مع الفلترة داخل الاستعلامات.

الخصائص الأساسية:

- نوع الـ distance: `COSINE`.
- فهرسة payload على: `status`, `category`, `tenant_id`, `tags`, `article_id`, `chunk_text`.
- البحث الافتراضي داخل `VectorDBService.search_collection(...)` هو `limit=10`.

## 7) توليد الإجابات عبر Groq

عند وجود `LLM_API_KEY`، يتم استدعاء Groq API بصيغة OpenAI-compatible عبر المسار:

- `POST /chat/completions`

الإعدادات الظاهرة في الكود:

- `temperature = 0.1`
- `top_p = 0.2`
- timeout = `60` ثانية

يوجد system prompt ثابت خاص بمسار RAG answer generation، ويُلزم النموذج بالاعتماد فقط على context الممرر وعدم اختلاق معلومات.

## 8) AI Workflow Compiler

يوجد مسار منفصل لتوليد workflow JSON من prompt نصي.

المكوّنات الأساسية:

- `AIWorkflowRequest`: prompt + workflow_name + tenant_id.
- `PromptBuilder`: يبني system prompt و user prompt.
- `WorkflowGenerator`: يستدعي LLM.
- `WorkflowValidator`: يتحقق من صحة الـ structure والـ expressions.
- `RepairPromptBuilder`: يحاول إصلاح الـ JSON إذا ظهرت أخطاء.

الـ node registry يضم الأنواع التالية:

- Triggers: `manual-trigger`, `webhook-trigger`, `form-trigger`, `schedule-trigger`, `app-event-trigger`
- Actions/Data/Control/Integration nodes متعددة
- AI nodes: `ai-router`, `ai-classifier`, `ai-summarizer`, `ai-custom`, `ai-extractor`, `ai-sentiment`, `ai-generator`
- Dynamic node: `dynamic-flow`

## 9) التخزين المحلي

الخدمة تحتفظ ببيانات محلية دائمة على القرص:

- `storage/documents.db`: SQLite metadata database.
- `storage/documents/<article_id>/original.<ext>`: الملف الأصلي.
- `storage/documents/<article_id>/content.md`: النص المستخرج بعد التحويل.
- `storage/documents/<article_id>/metadata.json`: metadata الخاص بالمستند.
- `qdrant_storage/`: تخزين Qdrant المحلي عندما يكون الوضع `local`.

لذلك الخدمة ليست stateless بالكامل.

## 10) المصادقة بين الخدمات

المتغير المستخدم للمصادقة بين الخدمة والعميل هو:

- `RAG_SERVICE_API_KEY`

ويُرسل العميل هذا المفتاح عبر الهيدر:

- `X-API-Key`

ملاحظة مهمة من الكود الحالي: دالة `verify_api_key` تحتوي `return` مبكر، لذلك فحص المفتاح غير منفذ فعلياً في النسخة الحالية.

## 11) النشر والتشغيل

يوجد `Dockerfile` خاص بالخدمة.

الخصائص الأساسية:

- Base image: `python:3.12-slim`
- المنفذ: `8000`
- التشغيل عبر `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`

يوجد أيضاً `docker-compose.yml` يشغّل الخدمة مع ربط المنفذ `8000:8000` وربط المجلدات المحلية للتخزين.

## 12) ملاحظات تنفيذية مختصرة

- الخدمة تعتمد على Jina AI للـ embeddings والـ reranking، وليس على نموذج محلي.
- البحث والمحادثة يستخدمان نفس طبقة الاسترجاع تقريباً، لكن `/chat` يمر بمرحلة توليد نهائي.
- AI workflow compiler لا يحفظ الـ workflow في قاعدة بيانات؛ هو فقط يولد JSON مُتحقق منه.

# RAG Service Setup & Quick Start Guide
# دليل تشغيل منظومة RAG الذكية بعد عملية الـ Clone

هذا الدليل يشرح بالتفصيل وبخطوات بسيطة ومباشرة كيفية إعداد وتشغيل **منظومة RAG الذكية** (فهرسة المستندات والمحادثة) بعد تحميل المشروع عبر `git clone`.

---

## 📌 1. المتطلبات الأساسية (Prerequisites)

* **Python**: إصدار `3.10` أو أحدث (تم الاختبار على Python `3.13.3`).
* **Git**: مثبت على جهازك.
* **Groq API Key**: مفتاح API مجاني أو مدفوع من منصة [Groq Cloud](https://console.groq.com/) لتشغيل نموذج Llama 3.3 70B.

---

## 🚀 2. خطوات التشغيل من الصفر (Step-by-Step Setup)

### الخطوة 1: استنساخ المشروع ودخول المجلد (Git Clone)
```bash
git clone <repository_url>
cd rag-service
```

---

### الخطوة 2: إنشاء البيئة الافتراضية وتفعيلها (Virtual Environment)

#### 🔹 على نظام Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

#### 🔹 على نظام Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### الخطوة 3: تثبيت المكتبات والمكونات (Install Dependencies)
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

> **ملاحظة:** سيقوم الأمر بتثبيت `FastAPI`, `Qdrant-Client`, `Sentence-Transformers`, `CrossEncoder`, `pdfplumber`, `python-docx`, `Groq Client` وكافة المكتبات اللازمة.

---

### الخطوة 4: إعداد ملف المتغيرات البيئية (`.env`)

قم بإنشاء ملف باسم `.env` في جذر المشروع (`rag-service/.env`) وأضف الإعدادات التالية:

```env
# قاعدة بيانات المتجهات المباشرة (التخزين على القرص الصلب)
QDRANT_MODE=local
QDRANT_PATH=./qdrant_storage
QDRANT_COLLECTION=knowledge_base
STORAGE_DIR=./storage

# نماذج التضمين وإعادة الترتيب (Embedding & Reranker)
EMBEDDING_MODEL=BAAI/bge-m3
RERANKER_MODEL=BAAI/bge-reranker-base

# إعدادات الذكاء الاصطناعي والاستنتاج (Groq LLM)
LLM_API_KEY=your_groq_api_key_here
LLM_MODEL=llama-3.3-70b-versatile
LLM_BASE_URL=https://api.groq.com/openai/v1

# عتبات الأداء والدقة
RERANKER_CONFIDENCE_THRESHOLD=0.35
```

> ⚠️ **مهم:** استبدل `your_groq_api_key_here` بمفتاح API الخاص بك من موقع Groq.

---

### الخطوة 5: التحقق واختبار حزمة الفحوصات (Run Tests)

تأكد من سلامة كود المشروع وتشغيل كافة الاختبارات بنجاح:
```bash
python -m pytest tests/
```
*يجب أن تظهر النتيجة: `22 passed`.*

---

### الخطوة 6: تشغيل الخادم والواجهة والتطبيق (Run Server)

لتشغيل السيرفر التفاعلي وواجهة لوحة التحكم:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🌐 3. الروابط المتاحة بعد التشغيل

بمجرد تشغيل خادم Uvicorn، يمكنك الوصول إلى الروابط التالية عبر المتصفح:

| الخدمة | الرابط (URL) | الوصف |
| :--- | :--- | :--- |
| **لوحة التحكم التفاعلية (FastHTML Dashboard)** | [http://localhost:8000/](http://localhost:8000/) | واجهة الرفع والفهرسة والمحادثة المباشرة |
| **توثيق الـ API التفاعلي (Swagger UI)** | [http://localhost:8000/docs](http://localhost:8000/docs) | اختبار جميع الـ Endpoints وتجربتها |
| **توثيق ReDoc** | [http://localhost:8000/redoc](http://localhost:8000/redoc) | توثيق تفصيلي للـ API |
| **فحص الصحة (Health Check)** | [http://localhost:8000/health](http://localhost:8000/health) | فحص حالة Qdrant والموديلات وGroq |

---

## 🛠️ 4. أهم الأوامر السريعة (Cheatsheet)

```bash
# تشغيل السيرفر على البورت 8000
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# تشغيل الفحوصات الآلية
python -m pytest tests/

# تحميل الموديلات مسبقاً (Optional Pre-download)
python download_model.py
```

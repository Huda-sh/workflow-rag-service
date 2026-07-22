# دليل نظام الـ RAG (Retrieval-Augmented Generation) في مشروع أتمتة سير العمل

يوضح هذا المستند الهدف من بناء خدمة الـ RAG المستقلة، والمكتبات والخدمات المستخدمة، وطرق إعدادها، وكيفية ربطها وتكاملها بشكل كامل مع الباك أند المبني بإطار العمل **Laravel**.

---

## 1. لماذا فعلنا هذا وما الهدف من هذه الخدمة؟ (Motivation & Goal)

في مشاريع **أتمتة سير العمل (Workflow Automation)**، تحتاج الأنظمة المؤتمتة إلى اتخاذ قرارات ذكية أو الإجابة على استفسارات المستخدمين بناءً على مستندات وملفات خاصة بالمؤسسة (مثل لوائح العمل، العقود، أدلة الاستخدام، السير الذاتية، إلخ). 

نماذج الذكاء الاصطناعي العامة (مثل GPT-4 أو Claude) لا تمتلك معرفة بهذه الملفات الخاصة بشكل افتراضي. هنا يأتي دور نظام **RAG (Retrieval-Augmented Generation)** لحل هذه المشكلة عن طريق:

1. **الربط المعرفي (Grounding)**: تزويد النموذج بالمعلومات الدقيقة والحديثة المستخرجة مباشرة من ملفاتك الخاصة لحظة طرح السؤال.
2. **الحد من الهلوسة (Reducing Hallucination)**: إجبار النموذج على الإجابة فقط بناءً على النصوص المسترجعة من مستنداتك، مما يضمن دقة عالية وموثوقية في بيئات العمل.
3. **توفير التكاليف**: بدلاً من إعادة تدريب النموذج (Fine-Tuning) وهو أمر مكلف ومعقد، نقوم بتحديث قاعدة البيانات المعرفية (Vector Database) مباشرة بمجرد رفع مستند جديد أو تعديله.

### هدف خدمة الميكروسيرفيس (Python Microservice Goal):
فصل عمليات المعالجة الكثيفة (عزل النصوص من الملفات، تقسيمها، وتوليد المتجهات الرياضية Embeddings باستخدام الذكاء الاصطناعي) عن خادم Laravel الأساسي. هذا يضمن بقاء نظام Laravel سريعاً وخفيفاً، بينما يقوم محرك بايثون بالتعامل مع عمليات الذكاء الاصطناعي بكفاءة مستخدماً طاقات المعالج الرسومي (GPU) أو المعالجة المتعددة.

---

## 2. الخدمات المطلوبة في البنية التحتية (Required Services)

يتطلب تشغيل نظام الـ RAG المتكامل ثلاثة عناصر رئيسية:

1. **Laravel Backend**: النظام الأساسي للمستخدمين، الصلاحيات، إدارة الملفات، وواجهات المستخدم. هو من يطلب فهرسة الملفات وهو من يستقبل الأسئلة ويولد الإجابة النهائية.
2. **Python FastAPI Microservice**: بوابة برمجية تستقبل الملفات، وتنسق عمل الأجزاء المختلفة.
3. **Qdrant Vector Database**: قاعدة بيانات متجهة متخصصة فائقة السرعة، تقوم بتخزين الكلمات على شكل أرقام (متجهات) وتتيح البحث الدلالي (Semantic Search) بناءً على المعنى وليس الكلمات الحرفية فقط.
4. **Embedding Model (`BAAI/bge-m3`)**: نموذج ذكاء اصطناعي محلي خفيف وممتاز جداً في فهم اللغة العربية واللغات المتعددة، يقوم بتحويل النص (مثلاً: "كيف أقدم طلب إجازة؟") إلى متجه من 1024 رقماً يمثل المعنى الدلالي للجملة.

---

## 3. المكتبات المستخدمة في ميكروسيرفيس بايثون (Used Libraries)

تم اختيار المكتبات التالية في ملف `requirements.txt` بعناية لتوفير أعلى أداء:

*   **`fastapi` & `uvicorn`**: لبناء واجهة برمجية (API) سريعة جداً وتدعم الطلبات غير المتزامنة (Asynchronous).
*   **`sentence-transformers` & `torch`**: لتشغيل نموذج الـ Embeddings (`BAAI/bge-m3`) وتوليد المتجهات محلياً بسرعة عالية.
*   **`qdrant-client`**: للاتصال بقاعدة بيانات Qdrant وإجراء عمليات الإدخال، الحذف، والبحث الدلالي.
*   **`pypdf` & `python-docx`**: لاستخراج النصوص البرمجية الخام من ملفات PDF وملفات Word (DOCX) المرفوعة.
*   **`pydantic-settings`**: لإدارة إعدادات البيئة ومتغيرات الـ `.env` بطريقة آمنة ومنظمة.

---

## 4. طريقة تطبيق الـ RAG في مشروع أتمتة سير العمل

تنقسم دورة حياة النظام إلى مرحلتين أساسيتين:

### المرحلة الأولى: فهرسة المستندات وتخزينها (Ingestion & Indexing Phase)
1. يرفع المستخدم مستنداً (مثل PDF أو DOCX) عبر واجهة Laravel.
2. يقوم Laravel بحفظ ملف المستند محلياً وتوليد معرف فريد له (UUID) وحفظه في قاعدة البيانات.
3. يرسل Laravel طلباً غير متزامن (عبر Queue Job) إلى ميكروسيرفيس بايثون (`POST /index-document`) يحتوي على الملف و الـ UUID.
4. يستقبل ميكروسيرفيس بايثون الملف ويستخرج النص كاملاً، ثم يقسمه إلى أجزاء (chunks) بحجم 500 حرف.
5. يقوم ميكروسيرفيس بايثون بتوليد الـ Vector Embeddings لكل جزء عبر نموذج `BAAI/bge-m3`.
6. يتم إدخال هذه الأجزاء والمتجهات إلى قاعدة بيانات Qdrant، مع ربطها بمعرف المستند (`document_id`).

### المرحلة الثانية: البحث والاسترجاع والتوليد (Retrieval & Generation Phase)
عندما يصل النظام إلى خطوة في سير العمل (مثال: رد تلقائي على بريد إلكتروني أو روبوت محادثة):
1. **الاستعلام**: يتم إرسال سؤال المستخدم إلى ميكروسيرفيس بايثون (أو توليد المتجه الخاص بالسؤال).
2. **البحث الدلالي**: يتم البحث في Qdrant عن أكثر النصوص شبهاً بسؤال المستخدم (Cosine Similarity).
3. **صياغة السياق (Context Prompt)**: يتم دمج النصوص المسترجعة مع السؤال الأصلي في قالب واحد (Prompt):
   ```text
   استعن بالمعلومات التالية فقط للإجابة على سؤال المستخدم:
   [النصوص المسترجعة من Qdrant]
   
   السؤال: [سؤال المستخدم]
   الرد:
   ```
4. **التوليد**: يرسل Laravel هذا القالب إلى نموذج ذكاء اصطناعي (مثل GPT-4o أو Claude) للحصول على إجابة دقيقة وموثقة.

---

## 5. طريقة إعداد وتشغيل الخدمة (How to Run)

لتشغيل الخدمة محلياً أو على السيرفر:

1. **إنشاء البيئة الوهمية وتثبيت المكتبات**:
   ```bash
   python -m venv .venv
   # تفعيل البيئة الوهمية (ويندوز)
   .venv\Scripts\Activate.ps1
   # تثبيت المكتبات
   pip install -r requirements.txt
   ```

2. **تهيئة ملف الإعدادات `.env`**:
   قم بإنشاء ملف `.env` في جذر المشروع:
   ```env
   # في وضع التطوير المحلي يمكن استخدام :memory: أو مجلد محلي لتخزين البيانات دون سيرفر منفصل
   QDRANT_URL=:memory:
   QDRANT_COLLECTION=workflow_knowledge_base
   EMBEDDING_MODEL=BAAI/bge-m3
   ```

3. **تحميل النموذج مسبقاً (اختياري لتفادي تأخير أول طلب)**:
   ```bash
   python download_model.py
   ```

4. **تشغيل سيرفر FastAPI**:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   يمكنك استعراض التوثيق التفاعلي للـ API عبر: `http://localhost:8000/docs`

---

## 6. كيف تتكامل الخدمة مع الباك أند لارفيل (Laravel Integration)

لتحقيق تكامل احترافي، يفضل اتباع الخطوات التالية في تطبيق Laravel:

### أ. هيكل قاعدة البيانات في Laravel
عند حفظ مستند في جدول `documents` في لارفيل، يجب توليد معرف فريد من نوع **UUID** لمزامنته مع Qdrant:

```php
// database/migrations/xxxx_xx_xx_create_documents_table.php
Schema::create('documents', function (Blueprint $table) {
    $table->uuid('id')->primary(); // سنستخدم هذا الـ UUID كـ document_id في Qdrant
    $table->string('title');
    $table->string('file_path');
    $table->timestamps();
});
```

### ب. رفع المستند وفهرسته بشكل خلفي (Queued Job)
لأن عملية استخراج النصوص وحساب المتجهات قد تأخذ بضع ثوانٍ، يجب تنفيذها خلف الكواليس باستخدام **Laravel Queue** حتى لا يتوقف المتصفح عند المستخدم.

قم بإنشاء Job في لارفيل:
```bash
php artisan make:job IndexDocumentInRAG
```

محتوى الـ Job:
```php
<?php

namespace App\Jobs;

use App\Models\Document;
use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Bus\Dispatchable;
use Illuminate\Queue\InteractsWithQueue;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;

class IndexDocumentInRAG implements ShouldQueue
{
    use Dispatchable, InteractsWithQueue, Queueable, SerializesModels;

    protected $document;

    public function __construct(Document $document)
    {
        $this->document = $document;
    }

    public function handle()
    {
        $filePath = Storage::path($this->document->file_path);
        
        if (!file_exists($filePath)) {
            return;
        }

        // إرسال الملف إلى ميكروسيرفيس بايثون
        $response = Http::asMultipart()
            ->attach(
                'file', 
                file_get_contents($filePath), 
                basename($filePath)
            )
            ->post('http://127.0.0.1:8000/index-document', [
                'document_id' => $this->document->id, // نربط المعرف الفريد
                'title'       => $this->document->title,
                'tags'        => 'workflow,automation' // وسوم اختيارية لتسهيل التصفية لاحقاً
            ]);

        if ($response->successful()) {
            // تحديث حالة المستند في لارفيل إلى "تمت الفهرسة"
            $this->document->update(['status' => 'indexed']);
        } else {
            // معالجة الخطأ أو إعادة المحاولة
            logger()->error('Failed to index document in RAG: ' . $response->body());
            throw new \Exception('RAG Ingestion Failed');
        }
    }
}
```

### ج. حذف المستند من نظام الـ RAG عند حذفه من لارفيل
عندما يقوم مدير النظام بحذف ملف من لارفيل، يجب إرسال طلب لمسح متجهات هذا الملف من Qdrant لضمان عدم استخدامها في الإجابات المستقبلية:

```php
// في الـ Controller الخاص بالملفات عند الحذف
public function destroy(Document $document)
{
    // 1. طلب الحذف من ميكروسيرفيس بايثون
    $response = Http::post('http://127.0.0.1:8000/delete-document', [
        'document_id' => $document->id
    ]);

    if ($response->successful()) {
        // 2. حذف الملف من القرص وقاعدة البيانات المحلية
        Storage::delete($document->file_path);
        $document->delete();
        
        return response()->json(['message' => 'Document deleted successfully from Laravel and Qdrant.']);
    }

    return response()->json(['error' => 'Failed to delete document from RAG index.'], 500);
}
```

### د. سيناريو الاسترجاع والتوليد (Retrieval & Answer Generation)
إذا كنت تريد تطبيق الاستعلام الدلالي للحصول على سياق إجابة:
يمكنك إما تفعيل البحث مباشرة من خلال استدعاء Qdrant (عبر حزم PHP الجاهزة) أو توسيع ميكروسيرفيس بايثون لإضافة endpoint للبحث الدلالي `/search` وإرجاع النصوص المطابقة لارفيل ليقوم بدمجها وإرسالها للـ LLM:

**مثال لتكامل Laravel مع خدمة الـ LLM بعد جلب السياق:**
```php
public function askAssistant(Request $request)
{
    $query = $request->input('query');

    // 1. استدعاء ميكروسيرفيس بايثون للبحث الدلالي (نفترض وجود endpoint باسم /search)
    $searchResponse = Http::post('http://127.0.0.1:8000/search', [
        'query' => $query,
        'limit' => 3
    ]);

    $context = "";
    if ($searchResponse->successful()) {
        $chunks = $searchResponse->json()['results'] ?? [];
        foreach ($chunks as $chunk) {
            $context .= $chunk['chunk_text'] . "\n\n";
        }
    }

    // 2. إرسال السؤال مع السياق المسترجع إلى OpenAI أو أي نموذج ذكاء اصطناعي من لارفيل
    $llmResponse = Http::withHeaders([
        'Authorization' => 'Bearer ' . config('services.openai.key')
    ])->post('https://api.openai.com/v1/chat/completions', [
        'model' => 'gpt-4o',
        'messages' => [
            ['role' => 'system', 'content' => "أنت مساعد ذكي في نظام أتمتة سير العمل. أجب على سؤال المستخدم بدقة وموثوقية بالاعتماد فقط على السياق التالي:\n\n" . $context],
            ['role' => 'user', 'content' => $query]
        ]
    ]);

    return response()->json([
        'answer' => $llmResponse->json()['choices'][0]['message']['content'] ?? 'عذراً، لم أتمكن من توليد إجابة.'
    ]);
}
```

---

## 7. نصائح وإرشادات هامة لأتمتة سير العمل

1. **اختيار حجم الأجزاء (Chunk Size)**: تم ضبط حجم الأجزاء في الكود الحالي على 500 حرف مع تداخل (Overlap) بمقدار 50 حرفاً. هذا الحجم ممتاز للمستندات العربية القصيرة والمتوسطة، حيث يحافظ على ترابط المعنى الإنشائي للجملة.
2. **استخدام الوسوم (Tags)**: استخدم وسوم سير العمل الخاصة بلارفيل (مثل اسم القسم أو رقم المشروع) عند الفهرسة لكي تستطيع لاحقاً تصفية البحث داخل Qdrant والبحث فقط في ملفات القسم المعني بالطلب بدلاً من البحث في كل المستندات.
3. **معالجة الأخطاء**: تأكد دائماً من وضع آليات للتعامل مع انقطاع الاتصال بميكروسيرفيس بايثون أو بقاعدة بيانات Qdrant بحيث لا يتوقف سير العمل بالكامل في حال تعطل خدمة الذكاء الاصطناعي مؤقتاً.

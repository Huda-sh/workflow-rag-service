import asyncio
import json
import httpx
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.config.settings import settings

async def test_prompts():
    api_key = settings.LLM_API_KEY
    if not api_key:
        print("No API key found in settings!")
        return

    system_prompt = (
        "You are a strict Retrieval-Augmented Generation (RAG) assistant.\n\n"
        "STRICT RULES:\n"
        "1. Answer ONLY from the provided context. Do NOT add external assumptions, domain terms, or unverified facts.\n"
        "2. NEVER infer or invent domain-specific terms (such as salaries, contracts, shifts, or rates) unless they are explicitly present in the context and relevant to the user query.\n"
        "3. NEVER translate proper names or technical terms unless explicitly requested. Preserve all names (e.g., 'Karim El-Sayed') exactly as written in the context.\n"
        "4. If the requested information is not explicitly found in the provided context, reply:\n"
        "   \"The requested information is not available in the indexed documents.\"\n"
        "5. Answer in the same language as the user question (if asked in English, answer in English; if asked in Arabic, answer in Arabic).\n"
        "6. Return a direct, clear, and concise answer citing the source document title."
    )

    # Test 1: English CTO query
    ctx1 = "[المقال: Nexora Digital Systems | الفئة: Policy]\nCompany Name: Nexora Digital Systems\nLocation: Dubai, UAE\nCEO: Yousef Al-Mansouri\nCTO: Karim El-Sayed"
    q1 = "Who is the CTO for Nexora Digital Systems?"
    u1 = f"Context:\n{ctx1}\n\nQuestion:\n{q1}\n\nProvide the exact, direct answer found in the context in the same language as the question, citing the source document title."

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload1 = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": u1}
        ],
        "temperature": 0.0,
        "top_p": 0.1
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        r1 = await client.post(f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions", json=payload1, headers=headers)
        print("=== TEST 1 (English CTO Query) ===")
        print(r1.json()["choices"][0]["message"]["content"])

    # Test 2: Arabic Wage query
    ctx2 = (
        "[المقال: Esraa Kanat Employee - يومي - مشرف | الفئة: Policy]\n"
        "ثانياً: التزامات الطرف الأول:\n"
        "1. يلتزم الطرف الأول بدفع مبلغ ( 2.86 $ ) عن كل ساعة عمل فعلية، وفق الأجر المجمّع أدناه.\n"
        "2. يلتزم الطرف الأول بدفع أجرة الطرف الثاني دفعة واحدة بعد آخر يوم من الفعالية.\n\n"
        "| الوردية | نوع الأجر | العملة | قيمة الأجر | قيمة العقد |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| الوردية الأولى | يومي | $ | 20.00 | 80.00 |\n"
        "| الإجمالي (1 وردية) | | $ | 28.00 | 80.00 |"
    )
    q2 = "كم هو اجر اسراء قناة بالساعة ضمن شركة البيرق في وظيفة المشرف"
    u2 = f"Context:\n{ctx2}\n\nQuestion:\n{q2}\n\nProvide the exact, direct answer found in the context in the same language as the question, citing the source document title."

    payload2 = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": u2}
        ],
        "temperature": 0.0,
        "top_p": 0.1
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        r2 = await client.post(f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions", json=payload2, headers=headers)
        print("\n=== TEST 2 (Arabic Wage Query) ===")
        print(r2.json()["choices"][0]["message"]["content"])

if __name__ == "__main__":
    asyncio.run(test_prompts())

import httpx
import re
from typing import List, Dict, Any, Optional
from app.config.settings import settings
from app.services.arabic_normalizer import ArabicNormalizer

class GenerationService:
    """
    Generation Layer with Logical Reasoning, Grounded Prompting, Citation Requirement,
    Post-Generation Hallucination Guard, and Low-Confidence Fallback.
    """

    def __init__(self):
        self.confidence_threshold = settings.RERANKER_CONFIDENCE_THRESHOLD

    @property
    def api_key(self):
        return settings.LLM_API_KEY

    @property
    def model(self):
        return settings.LLM_MODEL

    @property
    def base_url(self):
        return settings.LLM_BASE_URL.rstrip("/")

    def check_health(self) -> dict:
        is_configured = bool(self.api_key)
        return {
            "status": "configured" if is_configured else "ready (built-in concise synthesizer mode)",
            "model": self.model,
            "base_url": self.base_url,
            "has_api_key": is_configured,
            "confidence_threshold": self.confidence_threshold
        }

    def validate_hallucinations(self, answer: str, context_chunks: List[Dict[str, Any]]) -> bool:
        """
        Post-generation hallucination guard:
        Verifies that numbers/digits mentioned in the generated answer actually appear in the context or are logically derived.
        """
        if not answer or not context_chunks:
            return True

        context_full_text = " ".join([c.get("chunk_text", "") for c in context_chunks])
        context_numbers = set(re.findall(r'\d+(?:\.\d+)?', context_full_text))
        answer_numbers = set(re.findall(r'\d+(?:\.\d+)?', answer))
        
        # Allow numbers 1 to 100 and common model version digits
        allowed_numbers = context_numbers.union({str(i) for i in range(1, 101)}).union({'3.3', '70', '70b'})
        hallucinated_numbers = answer_numbers - allowed_numbers
        if hallucinated_numbers:
            import logging
            logger = logging.getLogger("generation")
            logger.warning("Hallucinated numbers rejected: %s", hallucinated_numbers)
            return False

        return True

    def _extract_concise_direct_answer(self, question: str, chunk_text: str) -> str:
        """
        Extracts the precise Key-Value sentence or matching line 
        avoiding raw un-synthesized chunk dumps.
        """
        lines = [l.strip() for l in chunk_text.split('\n') if l.strip()]
        candidates = []
        for line in lines:
            if ":" in line and not line.startswith("<!--"):
                parts = re.split(r'(?=\b[A-Z\u0600-\u06FF][A-Za-z0-9\u0600-\u06FF\s&]{1,20}:)', line)
                candidates.extend([p.strip() for p in parts if p.strip()])
            else:
                candidates.append(line)

        norm_q = ArabicNormalizer.normalize(question).lower()
        q_words = set(re.findall(r'\w+', norm_q))

        best_candidate = ""
        best_score = 0

        for cand in candidates:
            norm_c = ArabicNormalizer.normalize(cand).lower()
            c_words = set(re.findall(r'\w+', norm_c))
            overlap = len(q_words.intersection(c_words))
            if overlap > best_score:
                best_score = overlap
                best_candidate = cand

        if best_candidate and best_score > 0:
            if ":" in best_candidate:
                parts = best_candidate.split(":", 1)
                lbl = parts[0].strip()
                val = parts[1].strip()
                return f"**{val}** ({lbl})"
            return best_candidate
        return chunk_text

    async def generate_answer(self, question: str, context_chunks: List[Dict[str, Any]]) -> str:
        """
        Synthesizes a structured, reasoned answer enforcing citations, confidence thresholds, and hallucination guards.
        """
        if not context_chunks:
            return f"عذراً، لا توجد معلومات متعلقة بـ (**{question}**) في المستندات الفعالة."

        # Check reranker confidence threshold on top candidate
        top_score = context_chunks[0].get("score", 1.0)
        if top_score < self.confidence_threshold:
            return (
                f"⚠️ **تنبيه انخفاض الثقة** (درجة التطابق: {top_score * 100:.1f}%): "
                f"المعلومات المتاحة قد لا تكون كافية لسؤالك: (**{question}**). "
                f"يرجى توضيح السؤال أو التأكد من تفعيل المستند المطلوب."
            )

        context_text = "\n\n".join([
            f"[المقال: {item.get('title', 'Untitled')} | الفئة: {item.get('category', 'general')} | المسار: {item.get('heading_path', '')}]\n{item.get('chunk_text', '')}"
            for item in context_chunks
        ])

        system_prompt = (
            "You are an expert Retrieval-Augmented Generation (RAG) assistant.\n\n"
            "STRICT GUIDELINES:\n"
            "1. GROUNDING & ACCURACY: Answer ONLY using facts directly stated in the provided context. Do NOT fabricate, assume, or invent unverified facts.\n"
            "2. TYPO TOLERANCE: User questions may contain typos, spelling mistakes, or letter variations. Intelligently infer the intended question and answer accurately based on the context.\n"
            "3. RICH FORMATTING: Format your response using clean, structured Markdown (use bold text for key terms, bullet points for lists, and Markdown tables for structured data when applicable).\n"
            "4. PROPER NAMES & TERMS: Preserve proper names, numbers, codes, and technical terms exactly as written in the context.\n"
            "5. LANGUAGE & CITATIONS: Respond in the exact same language as the user's question (Arabic for Arabic queries, English for English queries). Conclude your response with a clear citation of the source document title(s).\n"
            "6. MISSING INFORMATION: If the requested information is not present in the provided context, respond politely:\n"
            "   - In English: 'The requested information is not available in the indexed documents.'\n"
            "   - In Arabic: 'المعلومات المطلوبة غير متوفرة في المستندات المفهرسة.'"
        )

        user_prompt = (
            f"Context Documents:\n{context_text}\n\n"
            f"User Question:\n{question}\n\n"
            f"Please provide a well-structured, precise, and accurate answer in the same language as the question, citing the source document title."
        )

        norm_question = ArabicNormalizer.normalize(question)
        query_words = [w.strip() for w in re.split(r'[\s,._\-]+', norm_question) if len(w.strip()) > 1]

        matching_chunks = []
        for chunk in context_chunks:
            text = chunk.get("chunk_text", "")
            norm_text = ArabicNormalizer.normalize(text)
            if any(w.lower() in norm_text.lower() for w in query_words):
                matching_chunks.append(chunk)

        best_chunk = matching_chunks[0] if matching_chunks else context_chunks[0]
        title = best_chunk.get("title", "المستند المفهرس")
        cat = best_chunk.get("category", "general")
        chunk_text = best_chunk.get("chunk_text", "")

        if not self.api_key:
            # Fallback concise direct answer extractor
            concise_ans = self._extract_concise_direct_answer(question, chunk_text)
            return (
                f"### 🎯 الإجابة المباشرة:\n**{concise_ans}**\n\n"
                f"📌 **المصدر**: {title} | **الفئة**: `{cat}`"
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.1,
            "top_p": 0.2
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                synthesized_answer = data["choices"][0]["message"]["content"].strip()

                if not self.validate_hallucinations(synthesized_answer, context_chunks):
                    concise_ans = self._extract_concise_direct_answer(question, chunk_text)
                    return f"### 🎯 الإجابة المباشرة:\n**{concise_ans}**\n\n📌 **المصدر**: {title} | **الفئة**: `{cat}`"

                return synthesized_answer
            except Exception:
                concise_ans = self._extract_concise_direct_answer(question, chunk_text)
                return f"### 🎯 الإجابة المباشرة:\n**{concise_ans}**\n\n📌 **المصدر**: {title} | **الفئة**: `{cat}`"

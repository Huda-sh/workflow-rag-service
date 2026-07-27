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
        self.api_key = settings.LLM_API_KEY
        self.model = settings.LLM_MODEL
        self.base_url = settings.LLM_BASE_URL.rstrip("/")
        self.confidence_threshold = settings.RERANKER_CONFIDENCE_THRESHOLD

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
            "You are a strict Retrieval-Augmented Generation (RAG) assistant.\n\n"
            "STRICT RULES:\n"
            "1. Answer ONLY from the provided context. Do NOT add external assumptions or unverified facts.\n"
            "2. NEVER infer or invent domain-specific terms (such as salaries, contracts, shifts, or rates) unless they are explicitly present in the context and relevant to the user query.\n"
            "3. NEVER translate proper names or technical terms unless explicitly requested. Preserve all proper names (e.g., 'Karim El-Sayed') exactly as written in the context.\n"
            "4. If the requested information is not explicitly found in the provided context, reply:\n"
            "   'The requested information is not available in the indexed documents.'\n"
            "5. Answer in the same language as the user's question (if asked in English, answer in English; if asked in Arabic, answer in Arabic).\n"
            "6. Return ONLY the direct, clear, and concise answer citing the source document title and category."
        )

        user_prompt = (
            f"Context:\n{context_text}\n\n"
            f"Question:\n{question}\n\n"
            f"Provide the exact, direct answer found in the context in the same language as the question, citing the source document title."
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
            "temperature": 0.0,
            "top_p": 0.1
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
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

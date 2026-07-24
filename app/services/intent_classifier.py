import re
from typing import Optional, Dict
from app.services.arabic_normalizer import ArabicNormalizer

class IntentClassifier:
    """
    Lightweight rule-based query intent classifier mapping user questions 
    to candidate categories ('FAQ', 'Policy', 'Procedure', 'Troubleshooting guide')
    for category-based retrieval score boosting.
    """

    INTENT_KEYWORDS: Dict[str, Dict[str, list]] = {
        "FAQ": {
            "ar": ["كيف", "لماذا", "متي", "هل", "ما هو", "ما هي", "كم", "ماذا", "سؤال", "استفسار"],
            "en": ["how", "why", "when", "what", "where", "is it", "can i", "faq", "question", "who"]
        },
        "Policy": {
            "ar": ["سياسه", "سياسات", "قانون", "قوانين", "لايحه", "لوائح", "ضوابط", "حقوق", "شروط", "احكام", "اجازات", "استحقاق"],
            "en": ["policy", "policies", "rule", "rules", "regulation", "guideline", "rights", "terms", "eligibility"]
        },
        "Procedure": {
            "ar": ["خطوات", "طريقه", "كيفيه", "اجراء", "اجراءات", "دليل", "خطوه", "تعليمات", "طريقه تقديم", "نموذج"],
            "en": ["procedure", "steps", "process", "how to", "guide", "instructions", "workflow", "action"]
        },
        "Troubleshooting guide": {
            "ar": ["مشكله", "عطل", "خطأ", "لا يعمل", "توقف", "بطء", "فشل", "تصليح", "حل مشكله", "رمز الخطأ"],
            "en": ["troubleshoot", "error", "issue", "problem", "failed", "bug", "fix", "not working", "crash", "repair"]
        }
    }

    @classmethod
    def predict_category(cls, query: str) -> Optional[str]:
        """
        Predicts probable document category for a given query string.
        """
        if not query or not query.strip():
            return None

        norm_query = ArabicNormalizer.normalize(query).lower()
        words = set(re.split(r'[\s,._\-]+', norm_query))

        best_category = None
        max_matches = 0

        for cat, lang_dict in cls.INTENT_KEYWORDS.items():
            matches = 0
            for kw in lang_dict["ar"] + lang_dict["en"]:
                if kw in norm_query or kw in words:
                    matches += 1
            if matches > max_matches:
                max_matches = matches
                best_category = cat

        return best_category if max_matches > 0 else None

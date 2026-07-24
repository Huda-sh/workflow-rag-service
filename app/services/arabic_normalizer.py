import re

class ArabicNormalizer:
    """
    Arabic Text Normalization Utility for RAG Ingestion & Query processing.
    Normalizes Alef (إأآ -> ا), Ta Marboota (ة -> ه), Alef Maqsoora (ى -> ي),
    strips diacritics (تنوين/تشكيل), and cleans whitespace.
    """

    @classmethod
    def normalize(cls, text: str) -> str:
        if not text:
            return ""

        # Remove Arabic diacritics / Tashkeel (فتحة، ضمة، كسرة، تنوين، شدة)
        tashkeel_pattern = re.compile(r'[\u0617-\u061A\u064B-\u0652]')
        text = re.sub(tashkeel_pattern, '', text)

        # Normalize Alef forms: أ, إ, آ -> ا
        text = re.sub(r'[إأآا]', 'ا', text)

        # Normalize Ta Marboota: ة -> ه
        text = re.sub(r'ة', 'ه', text)

        # Normalize Alef Maqsoora: ى -> ي
        text = re.sub(r'ى', 'ي', text)

        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)

        return text.strip()

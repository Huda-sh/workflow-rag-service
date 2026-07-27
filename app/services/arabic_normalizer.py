import unicodedata
import re

class ArabicNormalizer:
    """
    Arabic Text Normalization Utility for RAG Ingestion & Query processing.
    - Unicode NFKC Normalization (converts Arabic Presentation Forms U+FB50-FDFF & U+FE70-FEFF to standard Arabic)
    - Fixes reversed Arabic strings (e.g. 'دقعلا ةميق' -> 'قيمة العقد')
    - Normalizes Alef (إأآ -> ا), Ta Marboota (ة -> ه), Alef Maqsoora (ى -> ي)
    - Strips diacritics (تنوين/تشكيل) and cleans whitespace.
    """

    @classmethod
    def fix_reversed_arabic(cls, text: str) -> str:
        if not text:
            return ""
        
        words = text.split()
        reversed_triggers = {'ةميق', 'ةيدرولا', 'ةلمعلا', 'دقعلا', 'رجلأا', 'عون', 'لولاا', 'موي', 'لامجلإا', 'الاجمال', 'ةيلعف'}
        
        has_reversed = any(
            w in reversed_triggers or 
            (len(w) > 2 and w.startswith('ة') and not w.endswith('ة'))
            for w in words
        )
        
        if not has_reversed:
            return text

        fixed_words = []
        for word in words:
            # Preserve numbers (e.g. 2.86, 80.00), decimals, and English/punctuation tokens intact
            if re.match(r'^\d+(?:\.\d+)?$', word) or re.match(r'^[a-zA-Z0-9_\-.:@$#%&()+]+$', word):
                fixed_words.append(word)
            elif word in reversed_triggers or (len(word) > 2 and word.startswith('ة') and not word.endswith('ة')):
                fixed_words.append(word[::-1])
            else:
                fixed_words.append(word)
            
        fixed_words = fixed_words[::-1]
        return " ".join(fixed_words)

    @classmethod
    def normalize(cls, text: str) -> str:
        if not text:
            return ""

        # 1. Convert Arabic Presentation Forms & Compatibility characters to standard Unicode Arabic
        text = unicodedata.normalize('NFKC', text)

        # 2. Fix reversed Arabic strings if present from raw PDF text stream
        text = cls.fix_reversed_arabic(text)

        # 3. Remove Arabic diacritics / Tashkeel (فتحة، ضمة، كسرة، تنوين، شدة)
        tashkeel_pattern = re.compile(r'[\u0617-\u061A\u064B-\u0652]')
        text = re.sub(tashkeel_pattern, '', text)

        # 4. Remove Private Use Area unicode characters (\uE000-\uF8FF)
        text = re.sub(r'[\uE000-\uF8FF]', '', text)

        # 5. Normalize Alef forms: أ, إ, آ -> ا
        text = re.sub(r'[إأآا]', 'ا', text)

        # 6. Normalize Ta Marboota: ة -> ه
        text = re.sub(r'ة', 'ه', text)

        # 7. Normalize Alef Maqsoora: ى -> ي
        text = re.sub(r'ى', 'ي', text)

        # 8. Normalize whitespace
        text = re.sub(r'\s+', ' ', text)

        return text.strip()

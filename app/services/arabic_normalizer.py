import unicodedata
import re

class ArabicNormalizer:
    """
    Arabic Text Normalization & Clean Extraction Utility for RAG Ingestion & Query processing.
    - Unicode NFKC Normalization (converts Arabic Presentation Forms U+FB50-FDFF & U+FE70-FEFF to standard Arabic)
    - Reconstructs reversed Arabic word tokens and restores proper reading order
    - Provides clean, human-readable text output for chunks and UI display
    - Provides normalized keyword search representations for vector embeddings
    """

    COMMON_ARABIC_WORDS = [
        'يلتزم', 'الطرف', 'الأول', 'الاول', 'الثاني', 'بدفع', 'مبلغ', 'أجرة', 'اجرة', 'عن', 'كل', 'ساعة', 'عمل',
        'فعلية', 'وفق', 'الأجر', 'الاجر', 'المجمد', 'أدناه', 'ادناه', 'التزامات', 'شروط', 'العقد', 'قيمة', 'نوع',
        'الوردية', 'الأولى', 'الاولى', 'الإجمالي', 'الاجمالي', 'يومي', 'شهري', 'الشركة', 'شركه', 'البيرق',
        'للمراقبة', 'الأمنية', 'الامنية', 'سجل', 'تجاري', 'رقم', 'بريد', 'إلكتروني', 'الرياض', 'السعودية',
        'الفعالية', 'خلال', 'مدة', 'يزيد', 'تزيد', 'أكثر', 'دفعة', 'واحدة', 'تاريخ', 'انهاء', 'موافق', 'خصم', 'مشرف',
        'مدير', 'منطقة', 'عملية', 'حساب', 'بنكي', 'الراجحي', 'آيبان', 'هوية', 'جوال', 'عنوان', 'اتفاقية', 'تعاون',
        'ثانيا', 'ثانياً', 'أولا', 'أولاً', 'ثالثا', 'رابعا', 'خامسا', 'سادسا', 'سابعا', 'ثامنا', 'تاسعا', 'بعد', 'آخر', 'يوم', 'حالة', 'إلغاء'
    ]

    REVERSED_MAP = {}
    for w in COMMON_ARABIC_WORDS:
        REVERSED_MAP[w[::-1]] = w
        REVERSED_MAP[unicodedata.normalize('NFKC', w[::-1])] = w

    @classmethod
    def unreverse_word(cls, word: str) -> str:
        if not word:
            return ""
        if re.match(r'^\d+(?:\.\d+)?$', word) or re.match(r'^[a-zA-Z0-9_\-.:@$#%&()+]+$', word):
            return word
        norm_w = unicodedata.normalize('NFKC', word)
        if word in cls.REVERSED_MAP:
            return cls.REVERSED_MAP[word]
        if norm_w in cls.REVERSED_MAP:
            return cls.REVERSED_MAP[norm_w]
        if len(norm_w) > 2 and (norm_w.startswith('ة') or norm_w.startswith('ى') or norm_w.startswith('ـة')):
            return norm_w[::-1]
        return word

    @classmethod
    def fix_reversed_arabic(cls, text: str) -> str:
        if not text:
            return ""
        
        text = unicodedata.normalize('NFKC', text)
        words = text.split()
        fixed_words = [cls.unreverse_word(w) for w in words]
        return " ".join(fixed_words)

    @classmethod
    def clean_readable_text(cls, text: str) -> str:
        """
        Produces clean, human-readable Arabic text for storage and UI display.
        """
        if not text:
            return ""

        # 1. Unicode NFKC normalization
        text = unicodedata.normalize('NFKC', text)

        # 2. Remove Private Use Area unicode characters (\uE000-\uF8FF)
        text = re.sub(r'[\uE000-\uF8FF]', '', text)

        # 3. Remove Arabic diacritics / Tashkeel
        tashkeel_pattern = re.compile(r'[\u0617-\u061A\u064B-\u0652]')
        text = re.sub(tashkeel_pattern, '', text)

        # 4. Unreverse reversed Arabic word tokens
        text = cls.fix_reversed_arabic(text)

        # 5. Clean whitespace
        text = re.sub(r'[ \t]+', ' ', text)
        return text.strip()

    @classmethod
    def correct_typos(cls, text: str) -> str:
        """
        Deduplicates repeated characters and fixes common Arabic typing/spelling mistakes.
        """
        if not text:
            return ""

        # 1. Remove Tatweel (ـ)
        text = re.sub(r'ـ+', '', text)

        # 2. Deduplicate 2+ repeated Arabic letters (e.g. "سسسؤال" -> "سؤال", "استفسااار" -> "استفسار", "سياسسةة" -> "سياسة")
        text = re.sub(r'([أإآابتثجحخدذرزسشصضطظعغفقكلمنهويىة])\1+', r'\1', text)

        # 3. Deduplicate general 3+ repeated characters
        text = re.sub(r'(.)\1{2,}', r'\1', text)

        return text.strip()

    @classmethod
    def normalize(cls, text: str) -> str:
        """
        Normalizes text for fuzzy search indexing & embedding matching.
        Removes diacritics, corrects typos, normalizes Alef/Yaa/Ta forms, and cleans whitespace.
        """
        if not text:
            return ""

        text = cls.clean_readable_text(text)
        text = cls.correct_typos(text)

        # Normalize Alef forms: أ, إ, آ -> ا
        text = re.sub(r'[إأآا]', 'ا', text)

        # Normalize Ta Marboota: ة -> ه
        text = re.sub(r'ة', 'ه', text)

        # Normalize Alef Maqsoora: ى -> ي
        text = re.sub(r'ى', 'ي', text)

        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)

        return text.strip()


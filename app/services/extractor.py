import io
import os
import re
import logging
import tempfile
from typing import Tuple, Optional, List, Dict, Any

from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph

from app.config.settings import settings
from app.services.arabic_normalizer import ArabicNormalizer

logger = logging.getLogger(__name__)

def iter_block_items(parent):
    """
    Yield each paragraph and table child within parent (Document, Section, Cell)
    in true document reading order.
    """
    if hasattr(parent, 'element'):
        parent_elm = parent.element.body
    else:
        parent_elm = parent

    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)

class DocumentExtractor:
    """
    Extraction Layer with robust fallback chains and unified post-extraction cleaning.
    - PDF: Primary pdfplumber/pypdf (text + tables), Fallback to OpenDataLoader OCR when text density < threshold.
    - DOCX: Block-level iteration (iter_block_items) preserving true reading order, Heading 1/2/3 styles, and headers/footers.
    - TXT: Clean text reading with utf-8 / latin-1 fallback.
    - Post-Extraction Cleaning & BiDi / Arabic Normalization.
    - Post-Extraction Validation logging for low density or malformed tables.
    """

    @classmethod
    def extract_document(cls, file_bytes: bytes, filename: str, hybrid_mode: bool = True) -> Tuple[str, str, Dict[str, Any]]:
        """
        Extracts content from file_bytes and returns (markdown_content, source_format, validation_report).
        """
        ext = filename.split(".")[-1].lower() if "." in filename else ""

        if ext == "pdf":
            markdown_content, validation_report = cls.extract_pdf(file_bytes, hybrid_mode=hybrid_mode)
            return markdown_content, "markdown", validation_report
        elif ext in ["docx", "doc"]:
            markdown_content, validation_report = cls.extract_docx(file_bytes)
            return markdown_content, "markdown", validation_report
        elif ext == "txt":
            markdown_content, validation_report = cls.extract_txt(file_bytes)
            return markdown_content, "markdown", validation_report
        else:
            raise ValueError(f"Unsupported file format: .{ext}")

    @classmethod
    def clean_and_structure_text(cls, text: str) -> str:
        """
        Unified post-extraction cleaning:
        - Repair hyphenation and broken words across line breaks
        - BiDi text reordering (Arabic-specific number/name separation fix)
        - Remove page numbers and boilerplate headers/footers
        - Arabic normalization (Alef, Ta Marboota, Alef Maqsoora)
        - Whitespace normalization
        """
        if not text:
            return ""

        # 0. Strip control characters (\x00-\x1F, \x7F, \x7f) & zero-width spaces
        text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', ' ', text)
        text = text.replace('\x7f', ' ').replace('\u200b', '').replace('\u200e', '').replace('\u200f', '')

        # 1. Broken word / hyphenation repair
        text = re.sub(r'(\w+)-\n(\w+)', r'\1\2', text)

        # 2. Header/Footer noise removal (e.g., "Page 1 of 10", "صفحة 1 من 5")
        text = re.sub(r'(?i)(?:page|صفحة)\s+\d+\s+(?:of|من)\s+\d+', '', text)
        text = re.sub(r'<!-- Page \d+ -->', '', text)

        # 3. Concatenated student records / tabular line detector (e.g. 52713 هدى شاكرفراس 2424)
        record_matches = re.findall(r'(\b\d{4,6}\b\s+[\u0600-\u06FF\s\d]+?)(?=\s*\b\d{4,6}\b|\s*$)', text)

        if len(record_matches) >= 3:
            structured_sections = []
            for rec in record_matches:
                rec = rec.strip()
                id_match = re.match(r'^(\d{4,6})', rec)
                student_id = id_match.group(1) if id_match else ""
                body = rec[len(student_id):].strip()

                mark = ""
                mark_match = re.search(r'(\d{1,2})\1$|(\d{1,2})$', body)
                if mark_match:
                    mark = mark_match.group(1) or mark_match.group(2)
                    name_father = body[:mark_match.start()].strip()
                else:
                    name_father = body

                clean_name = re.sub(r'[ \t]+', ' ', name_father).strip()
                if not clean_name:
                    continue

                structured_sections.append(
                    f"### 👤 قيد طالب: {clean_name}\n"
                    f"- **الرقم الإمتحاني**: {student_id}\n"
                    f"- **اسم الطالب والمعلومات**: {clean_name}\n"
                    f"- **العلامة**: {mark if mark else 'غير مدخلة'}\n"
                    f"\n| الرقم الإمتحاني | اسم الطالب والقيد | العلامة |\n"
                    f"| --- | --- | --- |\n"
                    f"| {student_id} | {clean_name} | {mark if mark else '-'}"
                )

            if structured_sections:
                return "\n\n".join(structured_sections)

        # 4. Standard text cleaning & BiDi space separation
        text = re.sub(r'\b(\d{2})\1\b', r'\1', text)
        text = re.sub(r'(\d+)([\u0600-\u06FF])', r'\1 \2', text)
        text = re.sub(r'([\u0600-\u06FF])(\d+)', r'\1 \2', text)

        # 5. Arabic Human-Readable Cleaning & Word Un-Reversing
        text = ArabicNormalizer.clean_readable_text(text)
        
        # 6. Whitespace normalization
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    @classmethod
    def validate_extraction(cls, markdown_text: str, total_pages_or_blocks: int = 1, tables_count: int = 0) -> Dict[str, Any]:
        """
        Validates extraction density and table consistency.
        """
        warnings = []
        is_valid = True
        char_count = len(markdown_text.strip())
        
        # Density ratio: characters per page/block
        density = char_count / max(1, total_pages_or_blocks * 500)

        if density < settings.PDF_MIN_TEXT_DENSITY_THRESHOLD and char_count < 100:
            warnings.append(f"Low text density detected ({char_count} characters). Document may be scanned or image-only.")
            is_valid = False

        # Validate Markdown table formatting consistency
        table_lines = [l for l in markdown_text.split('\n') if l.strip().startswith('|')]
        if table_lines:
            col_counts = [len([c for c in l.split('|') if c.strip()]) for l in table_lines if '---' not in l]
            if col_counts and len(set(col_counts)) > 1:
                warnings.append("Inconsistent table column counts detected across rows.")

        if warnings:
            logger.warning("Document extraction validation warnings: %s", warnings)

        return {
            "warnings": warnings,
            "is_valid": is_valid,
            "density": float(density),
            "char_count": char_count,
            "tables_count": tables_count
        }

    @classmethod
    def extract_pdf(cls, file_bytes: bytes, hybrid_mode: bool = True) -> Tuple[str, Dict[str, Any]]:
        """
        PDF Extraction Fallback Chain:
        1. Primary: pdfplumber/pypdf for text + tables.
        2. Density Check: If extracted text density < settings.PDF_MIN_TEXT_DENSITY_THRESHOLD,
           trigger OpenDataLoader OCR mode.
        3. Format extracted tables separately and merge back as Markdown tables.
        """
        page_count = 1
        pdf_text_parts = []
        tables_found = 0

        # Step 1: Try pdfplumber / pypdf extraction
        try:
            import pdfplumber
            pdf_file = io.BytesIO(file_bytes)
            with pdfplumber.open(pdf_file) as pdf:
                page_count = max(1, len(pdf.pages))
                for page in pdf.pages:
                    tables = page.extract_tables()
                    table_markdowns = []
                    if tables:
                        tables_found += len(tables)
                        for table in tables:
                            clean_table = []
                            for row in table or []:
                                clean_row = [cls.clean_and_structure_text(cell or "") for cell in row]
                                if any(clean_row):
                                    clean_table.append(clean_row)
                            if clean_table:
                                # Reverse column order for RTL Arabic tables if table headers are in physical LTR order
                                first_row_concat = " ".join(clean_table[0])
                                if any(kw in first_row_concat for kw in ["قيمة", "دقعلا", "الوردية", "ةيدرولا", "نوع", "الأجر", "رجلأا", "العقد"]):
                                    clean_table = [row[::-1] for row in clean_table]

                                headers = clean_table[0]
                                rows_md = []
                                rows_md.append("| " + " | ".join(headers) + " |")
                                rows_md.append("| " + " | ".join(["---"] * len(headers)) + " |")
                                for row in clean_table[1:]:
                                    if len(row) < len(headers):
                                        row += [""] * (len(headers) - len(row))
                                    else:
                                        row = row[:len(headers)]
                                    rows_md.append("| " + " | ".join(row) + " |")
                                table_markdowns.append("\n".join(rows_md))

                    raw_text = page.extract_text() or ""
                    cleaned_text = cls.clean_and_structure_text(raw_text)
                    
                    page_md = []
                    if cleaned_text:
                        page_md.append(cleaned_text)
                    if table_markdowns:
                        page_md.append("\n\n" + "\n\n".join(table_markdowns))

                    if page_md:
                        pdf_text_parts.append("\n".join(page_md))
        except Exception:
            try:
                from pypdf import PdfReader
                pdf_file = io.BytesIO(file_bytes)
                reader = PdfReader(pdf_file)
                page_count = max(1, len(reader.pages))
                for page in reader.pages:
                    text = page.extract_text() or ""
                    if text.strip():
                        pdf_text_parts.append(cls.clean_and_structure_text(text))
            except Exception as pypdf_err:
                logger.warning("pypdf extraction failed: %s", pypdf_err)

        full_extracted_markdown = "\n\n".join(pdf_text_parts)
        validation_report = cls.validate_extraction(full_extracted_markdown, total_pages_or_blocks=page_count, tables_count=tables_found)

        # Step 2: Check text density threshold -> Fallback to OpenDataLoader OCR if density is too low
        if not validation_report["is_valid"] or len(full_extracted_markdown.strip()) < 50:
            logger.info("PDF text density is below threshold (density=%.4f). Triggering OpenDataLoader OCR fallback.", validation_report["density"])
            try:
                import opendataloader_pdf
                with tempfile.TemporaryDirectory() as temp_dir:
                    pdf_path = os.path.join(temp_dir, "input.pdf")
                    with open(pdf_path, "wb") as f:
                        f.write(file_bytes)
                    
                    # Try standard opendataloader conversion
                    opendataloader_pdf.convert(
                        input_path=pdf_path,
                        output_dir=temp_dir,
                        format="markdown"
                    )
                    
                    for root, _, files in os.walk(temp_dir):
                        for file in files:
                            if file.endswith(".md"):
                                with open(os.path.join(root, file), "r", encoding="utf-8", errors="ignore") as md_f:
                                    ocr_content = md_f.read()
                                    if ocr_content.strip():
                                        cleaned_ocr = cls.clean_and_structure_text(ocr_content)
                                        ocr_val = cls.validate_extraction(cleaned_ocr, total_pages_or_blocks=page_count)
                                        return cleaned_ocr, ocr_val
            except Exception as ocr_err:
                logger.warning("OpenDataLoader OCR fallback failed: %s", ocr_err)

        return full_extracted_markdown, validation_report

    @classmethod
    def extract_docx(cls, file_bytes: bytes) -> Tuple[str, Dict[str, Any]]:
        """
        DOCX Extraction using iter_block_items:
        - Preserves true reading order of paragraphs and tables.
        - Heading hierarchy extracted using paragraph style.name (Heading 1/2/3).
        - Extracts section headers/footers content.
        """
        from docx import Document as DocxDocument
        docx_file = io.BytesIO(file_bytes)
        doc = DocxDocument(docx_file)
        md_blocks = []
        tables_count = 0

        # 1. Extract Headers and Footers from doc sections
        for section in doc.sections:
            if section.header and section.header.paragraphs:
                hdr_text = " ".join([p.text.strip() for p in section.header.paragraphs if p.text.strip()])
                if hdr_text:
                    md_blocks.append(f"<!-- Section Header: {cls.clean_and_structure_text(hdr_text)} -->")

        # 2. Iterate block items in true reading order
        for block in iter_block_items(doc):
            if isinstance(block, Paragraph):
                text = block.text.strip()
                if not text:
                    continue
                clean_txt = cls.clean_and_structure_text(text)
                if not clean_txt:
                    continue

                style_name = block.style.name.lower() if block.style else ""
                if "heading 1" in style_name:
                    md_blocks.append(f"\n# {clean_txt}\n")
                elif "heading 2" in style_name:
                    md_blocks.append(f"\n## {clean_txt}\n")
                elif "heading 3" in style_name:
                    md_blocks.append(f"\n### {clean_txt}\n")
                elif "heading" in style_name:
                    md_blocks.append(f"\n#### {clean_txt}\n")
                else:
                    md_blocks.append(clean_txt)

            elif isinstance(block, Table):
                tables_count += 1
                rows = []
                for row in block.rows:
                    row_cells = [cls.clean_and_structure_text(cell.text).replace("\n", " ") for cell in row.cells]
                    if any(row_cells):
                        rows.append(row_cells)
                if rows:
                    headers = rows[0]
                    tbl_md = []
                    tbl_md.append("\n| " + " | ".join(headers) + " |")
                    tbl_md.append("| " + " | ".join(["---"] * len(headers)) + " |")
                    for r in rows[1:]:
                        if len(r) < len(headers):
                            r += [""] * (len(headers) - len(r))
                        else:
                            r = r[:len(headers)]
                        tbl_md.append("| " + " | ".join(r) + " |")
                    tbl_md.append("\n")
                    md_blocks.append("\n".join(tbl_md))

        # 3. Extract Footers
        for section in doc.sections:
            if section.footer and section.footer.paragraphs:
                ftr_text = " ".join([p.text.strip() for p in section.footer.paragraphs if p.text.strip()])
                if ftr_text:
                    md_blocks.append(f"<!-- Section Footer: {cls.clean_and_structure_text(ftr_text)} -->")

        full_md = "\n\n".join(md_blocks)
        validation_report = cls.validate_extraction(full_md, total_pages_or_blocks=len(doc.paragraphs) + tables_count, tables_count=tables_count)
        return full_md, validation_report

    @classmethod
    def extract_txt(cls, file_bytes: bytes) -> Tuple[str, Dict[str, Any]]:
        """
        Parses TXT bytes into Markdown format with cleaning & validation.
        """
        try:
            content = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            content = file_bytes.decode("latin-1")

        cleaned = cls.clean_and_structure_text(content)
        validation_report = cls.validate_extraction(cleaned, total_pages_or_blocks=1)
        return cleaned, validation_report

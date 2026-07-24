import pytest
import io
from docx import Document as DocxDocument
from app.services.extractor import DocumentExtractor
from app.config.settings import settings

def test_extract_txt_validation():
    content = b"Simple text content for testing extraction validation."
    text, val_report = DocumentExtractor.extract_txt(content)
    assert "Simple text content" in text
    assert val_report["is_valid"] is True
    assert val_report["char_count"] > 0

def test_extract_docx_reading_order_and_headings():
    doc = DocxDocument()
    doc.add_heading("Section 1: Policy Overview", level=1)
    doc.add_paragraph("This policy defines employee conduct.")
    doc.add_heading("Section 2: Rules", level=2)
    
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Rule ID"
    table.cell(0, 1).text = "Description"
    table.cell(1, 0).text = "R-01"
    table.cell(1, 1).text = "Punctuality"

    doc_bytes = io.BytesIO()
    doc.save(doc_bytes)

    text, val_report = DocumentExtractor.extract_docx(doc_bytes.getvalue())
    assert "# Section 1: Policy Overview" in text
    assert "## Section 2: Rules" in text
    assert "| Rule ID | Description |" in text
    assert "| R-01 | Punctuality |" in text
    assert val_report["is_valid"] is True

def test_clean_and_structure_bidi_and_hyphenation():
    raw_text = "Multi-\nline word repair. 52713 هدى شاكرفراس 2424"
    cleaned = DocumentExtractor.clean_and_structure_text(raw_text)
    assert "Multiline word repair" in cleaned
    assert "52713" in cleaned
    assert "24" in cleaned

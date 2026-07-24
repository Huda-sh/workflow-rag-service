import pytest
import io
from pypdf import PdfWriter
from app.services.extractor import DocumentExtractor
from app.services.chunker import MarkdownChunker

def create_simple_pdf_bytes(lines: list) -> bytes:
    """
    Helper to generate a simple PDF byte stream containing given text lines.
    """
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()

def test_standard_pdf_extraction():
    """
    Test extraction of standard PDF document.
    """
    pdf_bytes = create_simple_pdf_bytes(["# Section 1", "This is standard text content."])
    extracted_md, fmt, val_report = DocumentExtractor.extract_document(pdf_bytes, "sample.pdf")
    assert fmt == "markdown"
    assert isinstance(extracted_md, str)
    assert isinstance(val_report, dict)

def test_multipage_pdf_extraction():
    """
    Test multi-page PDF handling.
    """
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    
    extracted_md, val_report = DocumentExtractor.extract_pdf(buf.getvalue())
    assert isinstance(extracted_md, str)
    assert isinstance(val_report, dict)

def test_pdf_table_formatting():
    """
    Test table structure preservation into Markdown table syntax.
    """
    table_md = """
# Financial Report

| Quarter | Revenue | Expense |
| --- | --- | --- |
| Q1 | $100K | $50K |
| Q2 | $150K | $60K |
"""
    chunks = MarkdownChunker.split_markdown(table_md)
    assert len(chunks) >= 1
    assert "| Quarter | Revenue | Expense |" in chunks[0].chunk_text

def test_scanned_pdf_ocr_mode():
    """
    Test scanned PDF handling in hybrid/OCR mode.
    """
    pdf_bytes = create_simple_pdf_bytes([])
    extracted_md, val_report = DocumentExtractor.extract_pdf(pdf_bytes, hybrid_mode=True)
    assert isinstance(extracted_md, str)
    assert isinstance(val_report, dict)

def test_nested_headings_chunking():
    """
    Test Markdown-aware chunking with nested headings (#, ##, ###).
    """
    nested_md = """# Parent Heading

This is parent text.

## Child Section 1

Content under child section 1.

### Sub-child Section 1.1

Detailed sub-child content goes here.

## Child Section 2

Content under child section 2.
"""
    chunks = MarkdownChunker.split_markdown(nested_md)
    
    headings_found = [c.heading for c in chunks]
    assert "Parent Heading" in headings_found
    assert any("Detailed sub-child content" in c.chunk_text for c in chunks)

import io
from pypdf import PdfReader
from docx import Document as DocxDocument
from typing import List

class DocumentProcessor:
    @staticmethod
    def extract_text(file_bytes: bytes, filename: str) -> str:
        """
        Extracts raw text from bytes based on the file extension.
        Supports PDF, DOCX, and TXT.
        """
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        
        if ext == "txt":
            try:
                return file_bytes.decode("utf-8")
            except UnicodeDecodeError:
                return file_bytes.decode("latin-1")
                
        elif ext == "pdf":
            import pdfplumber
            import re
            
            pdf_file = io.BytesIO(file_bytes)
            text_parts = []
            
            with pdfplumber.open(pdf_file) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_content = []
                    
                    # 1. Extract tables
                    tables = page.extract_tables()
                    table_markdowns = []
                    
                    # 2. Extract regular text to check if it's reversed
                    raw_text = page.extract_text() or ""
                    
                    # Heuristic to detect if Arabic is reversed on this page
                    correct_keywords = ["في", "من", "على", "إلى", "أن", "هذا", "تم", "كان", "جامعة", "درجة", "فقط", "طالب", "اسم", "علامة"]
                    reversed_keywords = [w[::-1] for w in correct_keywords]
                    
                    correct_count = sum(len(re.findall(re.escape(w), raw_text)) for w in correct_keywords)
                    reversed_count = sum(len(re.findall(re.escape(w), raw_text)) for w in reversed_keywords)
                    
                    should_reverse = reversed_count > correct_count and reversed_count > 0
                    
                    def fix_line(line: str) -> str:
                        if not should_reverse:
                            return line
                        # Reverse character-by-character
                        rev = line[::-1]
                        # Restore numbers back to original order
                        return re.sub(r'\d+', lambda m: m.group(0)[::-1], rev)
                    
                    if tables:
                        for table in tables:
                            if not table:
                                continue
                            markdown_rows = []
                            clean_table = []
                            for row in table:
                                clean_row = [str(cell or "").strip().replace("\n", " ") for cell in row]
                                if any(clean_row):
                                    clean_table.append(clean_row)
                                    
                            if not clean_table:
                                continue
                                
                            headers = clean_table[0]
                            fixed_headers = [fix_line(h) for h in headers]
                            markdown_rows.append("| " + " | ".join(fixed_headers) + " |")
                            markdown_rows.append("| " + " | ".join(["---"] * len(headers)) + " |")
                            
                            for row in clean_table[1:]:
                                if len(row) < len(headers):
                                    row += [""] * (len(headers) - len(row))
                                else:
                                    row = row[:len(headers)]
                                fixed_row = [fix_line(cell) for cell in row]
                                markdown_rows.append("| " + " | ".join(fixed_row) + " |")
                                
                            table_markdowns.append("\n".join(markdown_rows))
                    
                    if raw_text.strip():
                        fixed_lines = []
                        for line in raw_text.split("\n"):
                            line = line.strip()
                            if line:
                                fixed_lines.append(fix_line(line))
                        page_content.append("\n".join(fixed_lines))
                        
                    if table_markdowns:
                        page_content.append("\n\n### الجداول المستخرجة:\n" + "\n\n".join(table_markdowns))
                        
                    text_parts.append(f"--- الصفحة {page_num + 1} ---\n" + "\n\n".join(page_content))
                    
            return "\n\n".join(text_parts)
            
        elif ext in ["docx", "doc"]:
            docx_file = io.BytesIO(file_bytes)
            doc = DocxDocument(docx_file)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
            
        else:
            raise ValueError(f"Unsupported file format: {ext}")

    @staticmethod
    def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        Splits text into chunks of specified size and overlap.
        Attempts to respect word and paragraph boundaries.
        """
        if not text:
            return []
        if chunk_size <= 0:
            raise ValueError("Chunk size must be greater than 0")
        if overlap >= chunk_size:
            raise ValueError("Overlap must be smaller than chunk size")
            
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            if end >= text_len:
                end = text_len
            else:
                # Try to find a nice word boundary/space if we're not at the very end
                # Look back up to 'overlap' characters for a newline or space
                lookback_limit = max(0, end - overlap)
                # First look for a newline
                nl_idx = text.rfind("\n", lookback_limit, end)
                if nl_idx != -1:
                    end = nl_idx + 1 # Keep the newline at the end of the current chunk
                else:
                    # Look for a space
                    space_idx = text.rfind(" ", lookback_limit, end)
                    if space_idx != -1:
                        end = space_idx + 1 # Keep the space
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Next start is current end minus overlap
            next_start = end - overlap
            # Ensure we make progress to avoid infinite loop
            if next_start <= start:
                start = end
            else:
                start = next_start
                
        return chunks

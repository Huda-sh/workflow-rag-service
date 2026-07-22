import pdfplumber
import os
import re

pdf_path = r"C:\Users\Asus\Downloads\Telegram Desktop\عملي نظم موزعة.pdf"

if not os.path.exists(pdf_path):
    print("PDF file not found!")
    exit(1)

def extract_pdf_content(pdf_path):
    text_parts = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            page_content = []
            
            # Extract tables
            tables = page.extract_tables()
            table_markdowns = []
            
            # Extract text
            raw_text = page.extract_text() or ""
            
            # Heuristic to detect if Arabic is reversed
            correct_keywords = ["في", "من", "على", "إلى", "أن", "هذا", "تم", "كان", "جامعة", "درجة", "فقط", "طالب", "اسم", "علامة"]
            reversed_keywords = [w[::-1] for w in correct_keywords]
            
            correct_count = sum(len(re.findall(re.escape(w), raw_text)) for w in correct_keywords)
            reversed_count = sum(len(re.findall(re.escape(w), raw_text)) for w in reversed_keywords)
            
            should_reverse = reversed_count > correct_count and reversed_count > 0
            
            def fix_line(line: str) -> str:
                if not should_reverse:
                    return line
                rev = line[::-1]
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

extracted_text = extract_pdf_content(pdf_path)

# Let's find "يمنى عتابا" or similar names in the final output
search_term = "يمنى"
print(f"Searching for '{search_term}' in the final extracted text...")

# Print lines containing the search term
lines = extracted_text.split("\n")
found = False
for i, line in enumerate(lines):
    if search_term in line or "عتابا" in line or "52753" in line:
        print(f"Line {i}: {line}")
        found = True

if not found:
    print("Not found! Let's print a sample of the extracted text (Page 17 section):")
    # Print a slice of text containing "Page 17"
    idx = extracted_text.find("الصفحة 17")
    if idx != -1:
        print(extracted_text[idx:idx+1500])
    else:
        print(extracted_text[:1000])

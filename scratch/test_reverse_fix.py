import pdfplumber
import os
import re

pdf_path = r"C:\Users\Asus\Downloads\Telegram Desktop\عملي نظم موزعة.pdf"

if not os.path.exists(pdf_path):
    print("PDF file not found!")
    exit(1)

def fix_reversed_arabic_line(line: str) -> str:
    # 1. Reverse the entire line character-by-character
    reversed_line = line[::-1]
    
    # 2. Find all numbers (sequences of digits) and reverse them back to their original order
    # This matches positive integers, decimals, and IDs
    def restore_number(match):
        return match.group(0)[::-1]
        
    fixed_line = re.sub(r'\d+', restore_number, reversed_line)
    return fixed_line

with pdfplumber.open(pdf_path) as pdf:
    # Check a few rows from Page 2 and Page 17
    for page_num in [1, 16]: # 0-indexed, so Page 2 and Page 17
        page = pdf.pages[page_num]
        tables = page.extract_tables()
        if not tables:
            continue
        print(f"\n================ Page {page_num + 1} (Fixed) ================")
        table = tables[0]
        
        # We will process each row in the table
        for r_idx in range(min(10, len(table))):
            row = table[r_idx]
            clean_row = [str(cell or "").strip().replace("\n", " ") for cell in row]
            row_str = " | ".join(clean_row)
            
            fixed_row_str = fix_reversed_arabic_line(row_str)
            print(f"Row {r_idx}: {fixed_row_str}")

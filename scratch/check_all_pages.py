import pdfplumber
import os

pdf_path = r"C:\Users\Asus\Downloads\Telegram Desktop\عملي نظم موزعة.pdf"

if not os.path.exists(pdf_path):
    print("PDF file not found!")
    exit(1)

with pdfplumber.open(pdf_path) as pdf:
    for page_num in range(len(pdf.pages)):
        page = pdf.pages[page_num]
        tables = page.extract_tables()
        if not tables:
            continue
        print(f"\n================ Page {page_num + 1} ================")
        table = tables[0]
        # Print the first 3 rows of this table
        for r_idx in range(min(4, len(table))):
            row = table[r_idx]
            clean_row = [str(cell or "").strip().replace("\n", " ") for cell in row]
            print(f"Row {r_idx}: {' | '.join(clean_row)}")

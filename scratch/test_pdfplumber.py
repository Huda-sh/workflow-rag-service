import pdfplumber
import os

pdf_path = r"C:\Users\Asus\Downloads\Telegram Desktop\عملي نظم موزعة.pdf"

if not os.path.exists(pdf_path):
    print("PDF file not found!")
    exit(1)

print("Opening PDF and extracting tables...")

with pdfplumber.open(pdf_path) as pdf:
    print(f"Total Pages: {len(pdf.pages)}")
    
    # Let's inspect page by page
    for i, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        if not tables:
            continue
            
        print(f"\n--- Page {i+1} Tables ---")
        for t_idx, table in enumerate(tables):
            print(f"Table {t_idx+1} has {len(table)} rows and {len(table[0]) if table else 0} columns")
            
            # Format row by row
            for r_idx, row in enumerate(table):
                # Clean row cells
                clean_row = [str(cell or "").strip().replace("\n", " ") for cell in row]
                row_str = " | ".join(clean_row)
                
                # Check if "يمنى" or "عتابا" or "52753" is in this row
                if "يمنى" in row_str or "عتابا" in row_str or "52753" in row_str:
                    print(f"Row {r_idx}: {row_str}")
                    
                    # Print adjacent rows for context
                    start_idx = max(0, r_idx - 3)
                    end_idx = min(len(table), r_idx + 4)
                    print("\nContext (adjacent rows):")
                    for j in range(start_idx, end_idx):
                        adj_row = [str(cell or "").strip().replace("\n", " ") for cell in table[j]]
                        indicator = "==>" if j == r_idx else "   "
                        print(f"{indicator} Row {j}: {' | '.join(adj_row)}")
                    print("-" * 50)

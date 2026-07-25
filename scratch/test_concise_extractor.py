import re

merged_text = "Employee Handbook 2026 Company Information\nCompany Name: Future Tech Solutions\nLocation: Dubai, UAE\nCEO: Ahmed Hassan\nHR Director: Sarah Johnson\nAnnual Leave Policy\nEmployees with less than one year of service are entitled to 14 days of annual leave."

def extract_concise_answer(question: str, text: str) -> str:
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    candidates = []
    for line in lines:
        if ":" in line and not line.startswith("<!--"):
            parts = re.split(r'(?=\b[A-Z\u0600-\u06FF][A-Za-z0-9\u0600-\u06FF\s&]{1,20}:)', line)
            candidates.extend([p.strip() for p in parts if p.strip()])
        else:
            candidates.append(line)

    q_words = set(re.findall(r'\w+', question.lower()))
    
    best_candidate = ""
    best_score = 0

    for cand in candidates:
        c_words = set(re.findall(r'\w+', cand.lower()))
        overlap = len(q_words.intersection(c_words))
        if overlap > best_score:
            best_score = overlap
            best_candidate = cand

    if best_candidate and best_score > 0:
        if ":" in best_candidate:
            parts = best_candidate.split(":", 1)
            lbl = parts[0].strip()
            val = parts[1].strip()
            return f"**{val}** ({lbl})"
        return best_candidate
    return text

print("Question: Who is the CEO")
print("Extracted Direct Answer:", extract_concise_answer("Who is the CEO", merged_text))

print("\nQuestion: What is company name")
print("Extracted Direct Answer:", extract_concise_answer("What is company name", merged_text))

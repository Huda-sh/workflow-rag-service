import re

sample_text = """
ن 33 52702 نور غانمرشاد 52703 نور مدادهبشار 2424 52704 نور نظامسامر 1313 52705 نور الدين البندقحري محمد 2323 52706 نور الهدى ابراهيمعساف 2121 52707 نورما الاحمداحمد 2525 52708 نورهان سليمانعبد العزيز 52709 هبه الخطيبخالد 2424 52710 هبة السيد حسنيوسف 52711 هبه عيعلي 2525 52712 هدايه الاحمديوسف 2525 52713 هدى شاكرفراس 2424 52714 هدى عطناويابراهيم 1111 52715 هديل برموسمب 30
"""

def extract_structured_student_records(text: str) -> str:
    # Match student records starting with 5-digit student IDs (e.g. 52702, 52713)
    record_matches = re.findall(r'(5\d{4}\s+[\u0600-\u06FF\s\d]+?)(?=\s*5\d{4}|\s*$)', text)
    
    sections = []
    for rec in record_matches:
        rec = rec.strip()
        id_match = re.match(r'^(5\d{4})', rec)
        student_id = id_match.group(1) if id_match else ""
        body = rec[len(student_id):].strip()

        mark = ""
        mark_match = re.search(r'(\d{1,2})\1$|(\d{1,2})$', body)
        if mark_match:
            mark = mark_match.group(1) or mark_match.group(2)
            name_father = body[:mark_match.start()].strip()
        else:
            name_father = body

        sections.append(
            f"### 👤 قيد طالب: {name_father}\n"
            f"- **الرقم الإمتحاني**: {student_id}\n"
            f"- **اسم الطالب ومعلومات القيد**: {name_father}\n"
            f"- **العلامة**: {mark if mark else 'غير مدخلة'}\n"
        )

    return "\n\n".join(sections)

print(extract_structured_student_records(sample_text))

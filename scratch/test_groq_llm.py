import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.generation_service import GenerationService

async def test_groq():
    gen_service = GenerationService()

    context_chunks = [
        {
            "title": "دليل شركة المستقبل",
            "category": "Policy",
            "heading_path": "Policy > Company Information",
            "chunk_text": "Company Information\nCompany Name: Future Tech Solutions\nLocation: Dubai, UAE\nCEO: Ahmed Hassan\nHR Director: Sarah Johnson\nWorking Hours: 9:00 AM to 5:00 PM"
        }
    ]

    question1 = "Who is the CEO?"
    print(f"\nQuestion 1: {question1}")
    answer1 = await gen_service.generate_answer(question1, context_chunks)
    print("Answer 1:", answer1)

    question2 = "من هو المدير التنفيذي؟ وما هي ساعات العمل؟"
    print(f"\nQuestion 2: {question2}")
    answer2 = await gen_service.generate_answer(question2, context_chunks)
    print("Answer 2:", answer2)

if __name__ == "__main__":
    asyncio.run(test_groq())

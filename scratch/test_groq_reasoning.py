import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.generation_service import GenerationService

async def test_reasoning():
    gen_service = GenerationService()

    context_chunks = [
        {
            "title": "company_policy",
            "category": "Policy",
            "heading_path": "Policy > Annual Leave Policy",
            "chunk_text": (
                "Annual Leave Policy\n\n"
                "Employees with less than one year of service are entitled to 14 days of annual leave.\n"
                "Employees with one to three years of service are entitled to 21 days of annual leave.\n"
                "Employees with more than three years of service are entitled to 30 days of annual leave."
            )
        }
    ]

    questions = [
        "How many annual leave days are given to employees with 2 years of service?",
        "كم عدد أيام الإجازة السنوية لموظف لديه سنتين في الخدمة؟",
        "Compare the annual leave policy with the security policy.",
        "Which employee has the longest years of service if EMP-001 has 2 years and EMP-004 has 5 years?"
    ]

    for q in questions:
        print(f"\n================ QUESTION ================")
        print(q)
        answer = await gen_service.generate_answer(q, context_chunks)
        print("\n================ SYNTHESIZED REASONING ANSWER ================")
        print(answer)

if __name__ == "__main__":
    asyncio.run(test_reasoning())

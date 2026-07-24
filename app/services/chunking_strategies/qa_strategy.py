import re
from typing import List, Dict, Any, Optional
from app.services.chunking_strategies.base import BaseChunkingStrategy, Chunk

class QAPairStrategy(BaseChunkingStrategy):
    """
    QA-pair Chunking Strategy (for 'FAQ' and 'Troubleshooting guide').
    Hybrid 2-Tier Logic:
    1. If the article contains a single Q&A (Title = Question, Body = Answer), 
       it creates 1 single Chunk preserving the full Q&A context.
    2. If the document contains multiple internal Q&A pairs (Q:, A:, س:, ## Question), 
       it splits at question boundaries so each Q&A unit becomes 1 standalone Chunk.
    Never splits a single Q&A pair mid-answer across chunk boundaries.
    """

    def chunk(
        self, 
        markdown_text: str, 
        category: str = "FAQ", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
        **kwargs
    ) -> List[Chunk]:
        if not markdown_text or not markdown_text.strip():
            return []

        meta = metadata or {}
        text = markdown_text.strip()
        article_title = meta.get("title", "").strip()

        # Detect internal Q&A patterns (Q:, Question:, Q1:, س:, سؤال:, Problem:, المشكلة:)
        qa_pattern = re.compile(
            r'(?=\n(?:#{1,6}\s+|(?:\*\*|\b)?(?:Q|Question|س|سؤال|Problem|المشكلة|Issue)\b[:\d\.\s\*\-]))',
            re.IGNORECASE
        )
        blocks = [b.strip() for b in qa_pattern.split(text) if b.strip()]

        if len(blocks) <= 1:
            # Single QA article -> 1 complete Chunk combining Title and Answer body
            question_title = article_title if article_title else "FAQ Item"
            full_qa_text = f"**Question**: {question_title}\n\n**Answer**:\n{text}"
            return [
                Chunk(
                    chunk_text=full_qa_text,
                    heading=question_title,
                    heading_path=f"{category} > {question_title}",
                    category=category,
                    metadata=meta
                )
            ]

        chunks: List[Chunk] = []
        for idx, block in enumerate(blocks):
            first_line = block.split('\n')[0].strip()
            heading_clean = re.sub(r'^[#\*\s\-]+', '', first_line)[:100]
            chunks.append(
                Chunk(
                    chunk_text=block,
                    heading=heading_clean,
                    heading_path=f"{category} > {heading_clean}",
                    category=category,
                    metadata=meta
                )
            )

        return chunks

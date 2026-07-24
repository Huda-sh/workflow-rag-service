import re
from typing import List, Dict, Any, Optional
from app.services.chunking_strategies.base import BaseChunkingStrategy, Chunk
from app.config.settings import settings

class DefaultStrategy(BaseChunkingStrategy):
    """
    Default Strategy for general text.
    Validates chunk_size and overlap bounds.
    If headings (# or ##) exist, parses heading hierarchy.
    Otherwise splits text using sliding window.
    """

    def chunk(
        self, 
        markdown_text: str, 
        category: str = "general", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None
    ) -> List[Chunk]:
        if not markdown_text or not markdown_text.strip():
            return []

        if chunk_size is not None and chunk_size <= 0:
            raise ValueError("Chunk size must be greater than 0")
        if overlap is not None and chunk_size is not None and overlap >= chunk_size:
            raise ValueError("Overlap must be smaller than chunk size")

        meta = metadata or {}
        c_size = chunk_size or (settings.MAX_SECTION_TOKENS * 4)
        c_overlap = overlap if overlap is not None else int(c_size * settings.CHUNK_OVERLAP_PERCENT)

        # Check if markdown contains explicit heading markers (#, ##, ###)
        if re.search(r'^(#{1,6})\s+', markdown_text, re.MULTILINE):
            from app.services.chunking_strategies.heading_strategy import HeadingBasedStrategy
            return HeadingBasedStrategy().chunk(markdown_text, category=category, metadata=meta, chunk_size=chunk_size, overlap=overlap)

        text = markdown_text.strip()
        chunks: List[Chunk] = []

        start = 0
        text_len = len(text)

        while start < text_len:
            end = start + c_size
            if end >= text_len:
                end = text_len
            else:
                lookback_limit = max(0, end - c_overlap)
                nl_idx = text.rfind("\n", lookback_limit, end)
                if nl_idx != -1:
                    end = nl_idx + 1
                else:
                    space_idx = text.rfind(" ", lookback_limit, end)
                    if space_idx != -1:
                        end = space_idx + 1

            chunk_content = text[start:end].strip()
            if chunk_content:
                chunks.append(
                    Chunk(
                        chunk_text=chunk_content,
                        heading="",
                        heading_path=category,
                        category=category,
                        metadata=meta
                    )
                )

            next_start = end - c_overlap
            if next_start <= start:
                start = end
            else:
                start = next_start

        return chunks

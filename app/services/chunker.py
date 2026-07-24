from typing import List, Dict, Any, Optional
from app.services.chunking_strategies.base import Chunk
from app.services.chunking_strategies.strategy_registry import strategy_registry

class MarkdownChunker:
    """
    Facade maintaining backward compatibility while dispatching category-aware strategies.
    """

    @classmethod
    def chunk_document(
        cls, 
        markdown_text: str, 
        category: str = "general", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None
    ) -> List[Chunk]:
        """
        Main entry point for category-aware multi-strategy chunking.
        """
        return strategy_registry.chunk_document(markdown_text, category=category, metadata=metadata, chunk_size=chunk_size, overlap=overlap)

    @classmethod
    def split_markdown(
        cls, 
        markdown_text: str, 
        chunk_size: int = 500, 
        overlap: int = 50,
        category: str = "general"
    ) -> List[Chunk]:
        """
        Backward-compatible method delegating to strategy registry.
        """
        return cls.chunk_document(markdown_text, category=category, chunk_size=chunk_size, overlap=overlap)

    @classmethod
    def split_text(cls, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        Splits text into chunks, returning plain strings.
        """
        chunks = cls.split_markdown(text, chunk_size=chunk_size, overlap=overlap)
        return [c.chunk_text for c in chunks]

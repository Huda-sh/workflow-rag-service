from typing import List, Tuple, Dict, Any
from app.services.extractor import DocumentExtractor
from app.services.chunker import MarkdownChunker, Chunk

class DocumentProcessor:
    """
    Orchestration service combining DocumentExtractor and MarkdownChunker.
    Maintains backward compatibility while leveraging Markdown-aware processing.
    """

    @staticmethod
    def extract_text(file_bytes: bytes, filename: str, hybrid_mode: bool = True) -> str:
        """
        Extracts document content as Markdown string.
        """
        content, _, _ = DocumentExtractor.extract_document(file_bytes, filename, hybrid_mode=hybrid_mode)
        return content

    @staticmethod
    def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        Splits text into chunks, returning plain strings.
        """
        chunks = MarkdownChunker.split_markdown(text, chunk_size=chunk_size, overlap=overlap)
        return [c.chunk_text for c in chunks]

    @staticmethod
    def process_document(
        file_bytes: bytes, 
        filename: str, 
        chunk_size: int = 500, 
        overlap: int = 50,
        hybrid_mode: bool = True,
        category: str = "general"
    ) -> Tuple[List[Chunk], str, Dict[str, Any]]:
        """
        Extracts content as Markdown and splits into heading-aware Chunk objects.
        Returns (chunks, source_format, validation_report).
        """
        content, source_format, validation_report = DocumentExtractor.extract_document(file_bytes, filename, hybrid_mode=hybrid_mode)
        chunks = MarkdownChunker.split_markdown(content, chunk_size=chunk_size, overlap=overlap)
        return chunks, source_format, validation_report

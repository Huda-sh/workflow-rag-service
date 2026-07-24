from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class Chunk(BaseModel):
    chunk_text: str
    heading: str = ""
    heading_path: str = ""
    category: str = "general"
    metadata: Dict[str, Any] = Field(default_factory=dict)

class BaseChunkingStrategy(ABC):
    """
    Abstract Base Class for Category-Aware Chunking Strategies.
    Enforces a strict, uniform interface across all chunking strategies.
    """

    @abstractmethod
    def chunk(
        self, 
        markdown_text: str, 
        category: str = "general", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
        **kwargs
    ) -> List[Chunk]:
        """
        Splits markdown text into a list of Chunk objects according to category strategy.
        """
        pass

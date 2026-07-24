from typing import Dict, List, Any, Optional
from app.services.chunking_strategies.base import BaseChunkingStrategy, Chunk
from app.services.chunking_strategies.qa_strategy import QAPairStrategy
from app.services.chunking_strategies.heading_strategy import HeadingBasedStrategy
from app.services.chunking_strategies.record_strategy import RecordLevelStrategy
from app.services.chunking_strategies.default_strategy import DefaultStrategy

class ChunkingStrategyRegistry:
    """
    Extensible Strategy Registry pattern for Category-Aware Chunking Dispatcher.
    Maps document category (FAQ, Policy, Procedure, Troubleshooting guide, etc.) to chunking strategy.
    Enforces strict uniform signature across all registered strategies.
    """

    def __init__(self):
        self._strategies: Dict[str, BaseChunkingStrategy] = {}
        self._default_strategy = DefaultStrategy()

        qa_strat = QAPairStrategy()
        heading_strat = HeadingBasedStrategy()
        record_strat = RecordLevelStrategy()

        self.register_strategy("faq", qa_strat)
        self.register_strategy("troubleshooting guide", qa_strat)
        self.register_strategy("troubleshooting", qa_strat)

        self.register_strategy("policy", heading_strat)
        self.register_strategy("procedure", heading_strat)

        self.register_strategy("table", record_strat)
        self.register_strategy("record", record_strat)
        self.register_strategy("grade", record_strat)

    def register_strategy(self, category_name: str, strategy: BaseChunkingStrategy):
        """
        Registers a new strategy for a given category name (case-insensitive).
        """
        self._strategies[category_name.strip().lower()] = strategy

    def get_strategy(self, category: str) -> BaseChunkingStrategy:
        """
        Retrieves matching strategy by category name, falling back to DefaultStrategy.
        """
        cat_key = (category or "").strip().lower()
        return self._strategies.get(cat_key, self._default_strategy)

    def chunk_document(
        self, 
        markdown_text: str, 
        category: str = "general", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
        **kwargs
    ) -> List[Chunk]:
        """
        Dispatches to the correct chunking strategy based on category via uniform interface.
        """
        strategy = self.get_strategy(category)
        return strategy.chunk(
            markdown_text, 
            category=category, 
            metadata=metadata, 
            chunk_size=chunk_size, 
            overlap=overlap, 
            **kwargs
        )

# Global Strategy Registry singleton
strategy_registry = ChunkingStrategyRegistry()

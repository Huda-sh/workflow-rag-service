import pytest
from app.services.chunker import MarkdownChunker
from app.services.chunking_strategies.base import BaseChunkingStrategy, Chunk
from app.services.chunking_strategies.strategy_registry import strategy_registry
from app.services.chunking_strategies.qa_strategy import QAPairStrategy
from app.services.chunking_strategies.heading_strategy import HeadingBasedStrategy
from app.services.chunking_strategies.record_strategy import RecordLevelStrategy

def test_qa_pair_strategy_never_splits_mid_answer():
    faq_content = """
Q: How do I request annual leave?
A: Submit a request via HR Portal at least 2 weeks in advance. Your manager must approve.

Q: What is the wifi password?
A: The wifi password for Guest-Network is Tech2026Pass.
"""
    chunks = strategy_registry.chunk_document(faq_content, category="FAQ")
    assert len(chunks) == 2
    assert "How do I request annual leave?" in chunks[0].chunk_text
    assert "HR Portal" in chunks[0].chunk_text
    assert "wifi password" in chunks[1].chunk_text
    assert chunks[0].category == "FAQ"

def test_heading_based_strategy_injects_heading_path():
    policy_content = """# Company Policy

## Leave Policy

### Sick Leave
Employees are entitled to 10 paid sick leave days per year.

### Annual Leave
Employees receive 20 days of paid annual leave per year.
"""
    chunks = strategy_registry.chunk_document(policy_content, category="Policy")
    assert len(chunks) >= 2
    assert any("Sick Leave" in c.heading for c in chunks)
    assert any("Policy > Leave Policy > Sick Leave" in c.heading_path for c in chunks)

def test_record_level_strategy_one_row_per_chunk():
    table_content = """# Student Grades

| ID | Name | Mark |
| --- | --- | --- |
| 101 | Alice | 95 |
| 102 | Bob | 88 |
"""
    chunks = strategy_registry.chunk_document(table_content, category="Table")
    assert len(chunks) == 2
    assert "Alice" in chunks[0].chunk_text
    assert "Mark" in chunks[0].chunk_text
    assert "Bob" in chunks[1].chunk_text

def test_custom_strategy_registration():
    class CustomStrategy(BaseChunkingStrategy):
        def chunk(self, markdown_text, category="custom", metadata=None, chunk_size=None, overlap=None, **kwargs):
            return [Chunk(chunk_text="CUSTOM: " + markdown_text, category=category)]

    strategy_registry.register_strategy("custom_cat", CustomStrategy())
    chunks = strategy_registry.chunk_document("test input", category="custom_cat")
    assert len(chunks) == 1
    assert chunks[0].chunk_text == "CUSTOM: test input"

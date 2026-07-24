import re
from typing import List, Dict, Any, Optional
from app.services.chunking_strategies.base import BaseChunkingStrategy, Chunk

class RecordLevelStrategy(BaseChunkingStrategy):
    """
    Record-Level Chunking Strategy (for Tabular/Structured Records).
    1 Table Row = 1 Chunk, always including column headers and Key-Value context in chunk text.
    """

    def chunk(
        self, 
        markdown_text: str, 
        category: str = "Table", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
        **kwargs
    ) -> List[Chunk]:
        if not markdown_text or not markdown_text.strip():
            return []

        meta = metadata or {}
        chunks: List[Chunk] = []

        lines = markdown_text.split("\n")
        n = len(lines)
        i = 0
        current_heading = ""

        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$')

        while i < n:
            line = lines[i]
            line_str = line.strip()
            
            match = heading_pattern.match(line_str)
            if match:
                current_heading = match.group(2).strip()
                i += 1
                continue

            if line_str.startswith("|") and (i + 1 < n and "---" in lines[i + 1]):
                headers_line = line_str
                i += 2
                
                table_rows = []
                while i < n and lines[i].strip().startswith("|"):
                    row_str = lines[i].strip()
                    if row_str and "---" not in row_str:
                        table_rows.append(row_str)
                    i += 1

                headers = [c.strip() for c in headers_line.split("|") if c.strip()]
                heading_prefix = f"## {current_heading}\n\n" if current_heading else ""

                for row_str in table_rows:
                    row_cells = [c.strip() for c in row_str.split("|") if c.strip()]
                    
                    kv_lines = []
                    for h, val in zip(headers, row_cells):
                        kv_lines.append(f"- **{h}**: {val}")
                    
                    structured_kv_text = "\n".join(kv_lines)
                    table_snippet = (
                        f"{heading_prefix}"
                        f"{structured_kv_text}\n\n"
                        f"| " + " | ".join(headers) + " |\n"
                        f"| " + " | ".join(["---"] * len(headers)) + " |\n"
                        f"| " + " | ".join(row_cells) + " |"
                    )
                    chunks.append(
                        Chunk(
                            chunk_text=table_snippet,
                            heading=current_heading,
                            heading_path=f"{category} > {current_heading}" if current_heading else category,
                            category=category,
                            metadata=meta
                        )
                    )
            else:
                i += 1

        if not chunks:
            blocks = [b.strip() for b in markdown_text.split("\n\n") if b.strip()]
            for b in blocks:
                chunks.append(
                    Chunk(
                        chunk_text=b,
                        heading=current_heading,
                        heading_path=category,
                        category=category,
                        metadata=meta
                    )
                )

        return chunks

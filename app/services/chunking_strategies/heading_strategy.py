import re
from typing import List, Dict, Any, Optional
from app.config.settings import settings
from app.services.chunking_strategies.base import BaseChunkingStrategy, Chunk

class HeadingBasedStrategy(BaseChunkingStrategy):
    """
    Heading-Based Chunking Strategy (for 'Policy' and 'Procedure').
    Splits by Markdown heading levels (##, ###) or plain-text section titles.
    Injects full heading_path (e.g. 'Policy > Leave > Sick Leave') for standalone context.
    If a section exceeds MAX_SECTION_TOKENS, applies recursive splitting with overlap 
    STRICTLY within section boundaries.
    """

    def chunk(
        self, 
        markdown_text: str, 
        category: str = "Policy", 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
        **kwargs
    ) -> List[Chunk]:
        if not markdown_text or not markdown_text.strip():
            return []

        meta = metadata or {}
        max_chars = chunk_size or (settings.MAX_SECTION_TOKENS * 4)
        overlap_chars = overlap if overlap is not None else int(max_chars * settings.CHUNK_OVERLAP_PERCENT)

        sections = self._parse_sections_with_path(markdown_text, category)
        chunks: List[Chunk] = []

        for heading_path, current_heading, section_text in sections:
            clean_text = section_text.strip()
            if not clean_text:
                continue

            context_prefix = f"<!-- Path: {heading_path} -->\n" if heading_path else ""

            if len(clean_text) <= max_chars:
                full_chunk_text = f"{context_prefix}{clean_text}" if context_prefix else clean_text
                chunks.append(
                    Chunk(
                        chunk_text=full_chunk_text,
                        heading=current_heading,
                        heading_path=heading_path,
                        category=category,
                        metadata=meta
                    )
                )
            else:
                sub_texts = self._split_text_within_section(clean_text, chunk_size=max_chars, overlap=overlap_chars)
                for sub_text in sub_texts:
                    full_chunk_text = f"{context_prefix}{sub_text}" if context_prefix else sub_text
                    chunks.append(
                        Chunk(
                            chunk_text=full_chunk_text,
                            heading=current_heading,
                            heading_path=heading_path,
                            category=category,
                            metadata=meta
                        )
                    )

        return chunks

    def _parse_sections_with_path(self, text: str, category: str) -> List[tuple]:
        lines = text.split("\n")
        sections = []
        heading_parts: Dict[int, str] = {}
        current_lines: List[str] = []

        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$')
        sec_title_pattern = re.compile(r'^([A-Z\u0600-\u06FF][A-Za-z0-9\u0600-\u06FF\s&]{2,45}):?$')
        exclude_starts = ('If ', 'In case', 'When ', 'Do ', 'The ', 'An ', 'A ', 'Employees', 'Passwords', 'Open ', 'Assign ', 'Perform ', 'Replace ', 'Close ', 'Evacuate ', 'Use ', 'Assemble ', 'Contact ')

        def is_standalone_header(line: str) -> bool:
            line_str = line.strip()
            if not line_str or len(line_str) > 45 or len(line_str) < 3:
                return False
            if line_str.startswith(exclude_starts):
                return False
            if '\t' in line_str or '|' in line_str:
                return False
            if any(p in line_str for p in ['.', ',', ';', '!', '?', '$', '@', 'http', '=']):
                return False
            if ':' in line_str and not line_str.endswith(':'):
                return False
            return sec_title_pattern.match(line_str) is not None

        def get_path_str() -> str:
            levels = sorted(heading_parts.keys())
            path_items = [category] + [heading_parts[lvl] for lvl in levels]
            return " > ".join(path_items)

        def get_current_heading() -> str:
            if not heading_parts:
                return ""
            max_lvl = max(heading_parts.keys())
            return heading_parts[max_lvl]

        for line in lines:
            line_str = line.strip()
            md_match = heading_pattern.match(line_str)
            sec_match = is_standalone_header(line_str)

            if md_match or sec_match:
                if current_lines:
                    content = "\n".join(current_lines).strip()
                    if content:
                        sections.append((get_path_str(), get_current_heading(), content))
                    current_lines = []

                if md_match:
                    level = len(md_match.group(1))
                    title = md_match.group(2).strip()
                else:
                    level = 2
                    title = line_str.rstrip(':').strip()

                keys_to_del = [k for k in heading_parts.keys() if k >= level]
                for k in keys_to_del:
                    del heading_parts[k]

                heading_parts[level] = title
                current_lines.append(f"## {title}" if not md_match else line_str)
            else:
                current_lines.append(line)

        if current_lines:
            content = "\n".join(current_lines).strip()
            if content:
                sections.append((get_path_str(), get_current_heading(), content))

        return sections

    def _split_text_within_section(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        if not text:
            return []
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            if end >= text_len:
                end = text_len
            else:
                lookback_limit = max(0, end - overlap)
                nl_idx = text.rfind("\n", lookback_limit, end)
                if nl_idx != -1:
                    end = nl_idx + 1
                else:
                    space_idx = text.rfind(" ", lookback_limit, end)
                    if space_idx != -1:
                        end = space_idx + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            next_start = end - overlap
            if next_start <= start:
                start = end
            else:
                start = next_start

        return chunks

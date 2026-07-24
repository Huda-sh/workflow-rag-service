# Changelog

All notable changes to the RAG Microservice for the Multi-Category Knowledge Base System are documented in this file.

## [2.0.0] - 2026-07-24

### Added
- **Category-Aware Strategy Dispatcher Chunking**:
  - `ChunkingStrategyRegistry` mapping document categories (`FAQ`, `Policy`, `Procedure`, `Troubleshooting guide`, `Table`) to specialized chunking strategies.
  - `QAPairStrategy`: Preserves Q&A / Problem-Solution pairs intact as single standalone chunks with title-as-question hybrid fallback.
  - `HeadingBasedStrategy`: Heading hierarchy splitting (`##`, `###`), `heading_path` context injection ("Policy > Leave > Sick Leave"), and section-restricted recursive token splitting with 15% overlap.
  - `RecordLevelStrategy`: Enforces 1 table row = 1 chunk with column headers attached.
  - `DefaultStrategy`: Configurable sliding window chunking.
- **Extraction Layer Fallbacks & Validations**:
  - PDF fallback chain: Primary `pdfplumber` (text + tables), fallback to `opendataloader-pdf` OCR mode when text density < `PDF_MIN_TEXT_DENSITY_THRESHOLD`.
  - DOCX reading order preservation using `iter_block_items` block-level iteration, heading style mapping (Heading 1/2/3), and header/footer extraction.
  - Post-extraction validation report flagging low text density and malformed table column counts.
- **Server-Side Status Filtering & Intent Score Boosting**:
  - Mandatory Qdrant filter `status == "active"` applied server-side on search/chat queries. Inactive articles never appear in results.
  - `IntentClassifier`: Rule-based query intent prediction (FAQ, Policy, Procedure, Troubleshooting guide) applying category score boosting (+0.15).
- **New API Endpoints**:
  - `PATCH /toggle-status`: Toggles `status` across all chunks of an `article_id` via Qdrant `set_payload` without reindexing.
  - Expanded request/response Pydantic models with `category`, `status`, `article_id`, `heading_path`.
- **Generation & Validation Layer**:
  - Grounded system prompt requiring citations (`title` and `category`).
  - Post-generation hallucination guard verifying numbers/digits mentioned in synthesized response exist in context chunks.
  - Low-confidence uncertainty notice when reranker confidence score falls below `RERANKER_CONFIDENCE_THRESHOLD`.
- **Migration Script**:
  - `scripts/migrate_chunking.py`: One-time script to re-chunk and re-index existing Qdrant points using strategy dispatcher with before/after chunk count reporting.

### Changed
- Refactored `DocumentExtractor`, `DocumentProcessor`, `VectorDBService`, `GenerationService`, and `endpoints.py`.
- Configured configurable thresholds in `app/config/settings.py`: `PDF_MIN_TEXT_DENSITY_THRESHOLD`, `MAX_SECTION_TOKENS`, `CHUNK_OVERLAP_PERCENT`, `RERANKER_CONFIDENCE_THRESHOLD`.

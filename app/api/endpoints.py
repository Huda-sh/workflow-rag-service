from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status as http_status
from typing import Optional
import uuid

from app.schemas.document import (
    IndexDocumentResponse,
    ReindexDocumentResponse,
    ToggleStatusRequest,
    ToggleStatusResponse,
    DeleteDocumentRequest,
    DeleteDocumentResponse,
    SearchRequest,
    SearchResponse,
    SearchResultItem,
    ChatRequest,
    ChatResponse,
    HealthResponse
)

from app.services.document_processor import DocumentProcessor
from app.services.chunking_strategies.strategy_registry import strategy_registry
from app.services.embedding_service import EmbeddingService
from app.services.vector_db import VectorDBService
from app.services.generation_service import GenerationService
from app.services.reranker import RerankerService

router = APIRouter()

embedding_service = EmbeddingService()
vector_db_service = VectorDBService()
generation_service = GenerationService()
reranker_service = RerankerService()

@router.get("/health", response_model=HealthResponse, status_code=http_status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint verifying Qdrant connectivity, Embedding model, Reranker, and LLM status.
    """
    qdrant_health = vector_db_service.check_health()
    embedding_health = embedding_service.check_health()
    llm_health = generation_service.check_health()
    
    is_healthy = qdrant_health.get("status") == "connected"
    overall_status = "healthy" if is_healthy else "degraded"
    
    return HealthResponse(
        status=overall_status,
        qdrant=qdrant_health,
        embedding_model=embedding_health,
        llm_provider=llm_health
    )

@router.post("/index-document", response_model=IndexDocumentResponse, status_code=http_status.HTTP_201_CREATED)
async def index_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    tenant_id: Optional[str] = Form("default"),
    tags: Optional[str] = Form(None),
    document_id: Optional[str] = Form(None),
    article_id: Optional[str] = Form(None),
    category: Optional[str] = Form("general"),
    status: Optional[str] = Form("active")
):
    """
    Extracts text from uploaded file (PDF, DOCX, TXT), splits into category-aware chunks,
    generates embeddings, and indexes them in Qdrant with tenant isolation and metadata schema.
    """
    filename = file.filename or "unknown"
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    
    if ext not in ["pdf", "docx", "txt"]:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: .{ext}. Supported formats: PDF, DOCX, TXT."
        )
        
    try:
        file_bytes = await file.read()
        target_article_id = article_id or document_id or str(uuid.uuid4())
        doc_title = title or filename
        tenant = tenant_id or "default"
        cat = category or "general"
        doc_status = status or "active"
        
        # 1. Extract content and chunk via Strategy Dispatcher
        content = DocumentProcessor.extract_text(file_bytes, filename)
        chunks = strategy_registry.chunk_document(content, category=cat, metadata={"title": doc_title})
        
        if not chunks:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="Document content is empty or could not produce valid chunks."
            )
            
        chunk_texts = [c.chunk_text for c in chunks]
        
        # 2. Generate embeddings
        embeddings = embedding_service.get_embeddings(chunk_texts)
        tags_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
            
        if len(embeddings) > 0:
            vector_size = len(embeddings[0])
            vector_db_service.ensure_collection(vector_size)
            
        vector_db_service.upsert_chunks(
            document_id=target_article_id,
            article_id=target_article_id,
            title=doc_title,
            tenant_id=tenant,
            tags=tags_list,
            doc_type=ext,
            chunks=chunks,
            embeddings=embeddings,
            source_format="markdown",
            category=cat,
            status=doc_status
        )
        
        return IndexDocumentResponse(
            document_id=target_article_id,
            article_id=target_article_id,
            title=doc_title,
            category=cat,
            tenant_id=tenant,
            chunks_count=len(chunks),
            status=doc_status
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error indexing document: {str(e)}"
        )

@router.post("/reindex-document", response_model=ReindexDocumentResponse)
async def reindex_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    tenant_id: Optional[str] = Form("default"),
    tags: Optional[str] = Form(None),
    document_id: Optional[str] = Form(None),
    article_id: Optional[str] = Form(None),
    category: Optional[str] = Form("general"),
    status: Optional[str] = Form("active")
):
    """
    Deletes existing vector chunks for article_id and re-indexes content using category strategy.
    """
    try:
        target_article_id = article_id or document_id
        if not target_article_id:
            raise HTTPException(status_code=400, detail="Missing document_id or article_id for reindexing.")
            
        tenant = tenant_id or "default"
        vector_db_service.delete_document(document_id=target_article_id, tenant_id=tenant)
        
        filename = file.filename or "unknown"
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        
        if ext not in ["pdf", "docx", "txt"]:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: .{ext}."
            )
            
        file_bytes = await file.read()
        doc_title = title or filename
        cat = category or "general"
        doc_status = status or "active"

        content = DocumentProcessor.extract_text(file_bytes, filename)
        chunks = strategy_registry.chunk_document(content, category=cat, metadata={"title": doc_title})
        if not chunks:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="Failed to produce chunks from file."
            )
            
        chunk_texts = [c.chunk_text for c in chunks]
        embeddings = embedding_service.get_embeddings(chunk_texts)
        tags_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        
        if len(embeddings) > 0:
            vector_db_service.ensure_collection(len(embeddings[0]))
            
        vector_db_service.upsert_chunks(
            document_id=target_article_id,
            article_id=target_article_id,
            title=doc_title,
            tenant_id=tenant,
            tags=tags_list,
            doc_type=ext,
            chunks=chunks,
            embeddings=embeddings,
            source_format="markdown",
            category=cat,
            status=doc_status
        )
        
        return ReindexDocumentResponse(
            document_id=target_article_id,
            article_id=target_article_id,
            title=doc_title,
            category=cat,
            tenant_id=tenant,
            chunks_count=len(chunks),
            status=doc_status
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error re-indexing document: {str(e)}"
        )

@router.patch("/toggle-status", response_model=ToggleStatusResponse)
async def toggle_status(request: ToggleStatusRequest):
    """
    Updates status ('active' or 'inactive') across all chunks of an article_id via Qdrant set_payload without reindexing.
    """
    try:
        vector_db_service.update_article_status(
            article_id=request.article_id,
            status=request.status,
            tenant_id=request.tenant_id
        )
        return ToggleStatusResponse(
            article_id=request.article_id,
            status=request.status,
            message=f"Successfully updated status of article '{request.article_id}' to '{request.status}'"
        )
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating article status: {str(e)}"
        )

@router.post("/delete-document", response_model=DeleteDocumentResponse)
async def delete_document(request: DeleteDocumentRequest):
    """
    Deletes vector chunks associated with document_id / article_id and optional tenant_id.
    """
    try:
        vector_db_service.delete_document(document_id=request.document_id, tenant_id=request.tenant_id)
        return DeleteDocumentResponse(
            document_id=request.document_id,
            status="deleted"
        )
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting document: {str(e)}"
        )

@router.post("/search", response_model=SearchResponse)
async def search_documents(request: SearchRequest):
    """
    Performs Hybrid search + Server-side status filter ('active') + Intent score boosting + Reranker scoring.
    """
    try:
        query_vector = embedding_service.get_embedding(request.query)
        raw_results = vector_db_service.search_collection(
            query_vector=query_vector,
            query_text=request.query,
            limit=15,
            tenant_id=request.tenant_id,
            filter_tags=request.tags,
            status_filter=request.status_filter or "active",
            target_category=request.category
        )
        
        candidate_dicts = []
        for point in raw_results:
            payload = point.payload or {}
            candidate_dicts.append({
                "chunk_text": payload.get("chunk_text", ""),
                "title": payload.get("title", "Untitled"),
                "document_id": payload.get("document_id", ""),
                "article_id": payload.get("article_id", payload.get("document_id", "")),
                "category": payload.get("category", "general"),
                "status": payload.get("status", "active"),
                "tenant_id": payload.get("tenant_id"),
                "heading": payload.get("heading"),
                "heading_path": payload.get("heading_path"),
                "source_format": payload.get("source_format"),
                "tags": payload.get("tags", []),
                "score": float(point.score)
            })
            
        reranked_results = reranker_service.rerank(request.query, candidate_dicts, top_k=request.limit or 10)
        formatted_results = [SearchResultItem(**item) for item in reranked_results]
            
        return SearchResponse(
            query=request.query,
            results=formatted_results
        )
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error performing similarity search: {str(e)}"
        )

@router.post("/chat", response_model=ChatResponse)
async def chat_with_documents(request: ChatRequest):
    """
    Retrieves active context chunks via Hybrid search + Reranker pipeline and synthesizes answer using LLM.
    """
    try:
        query_vector = embedding_service.get_embedding(request.question)
        raw_results = vector_db_service.search_collection(
            query_vector=query_vector,
            query_text=request.question,
            limit=15,
            tenant_id=request.tenant_id,
            filter_tags=request.tags,
            status_filter="active",
            target_category=request.category
        )
        
        candidate_dicts = []
        for point in raw_results:
            payload = point.payload or {}
            candidate_dicts.append({
                "chunk_text": payload.get("chunk_text", ""),
                "title": payload.get("title", "Untitled"),
                "document_id": payload.get("document_id", ""),
                "article_id": payload.get("article_id", payload.get("document_id", "")),
                "category": payload.get("category", "general"),
                "status": payload.get("status", "active"),
                "tenant_id": payload.get("tenant_id"),
                "heading": payload.get("heading"),
                "heading_path": payload.get("heading_path"),
                "source_format": payload.get("source_format"),
                "tags": payload.get("tags", []),
                "score": float(point.score)
            })
            
        reranked_results = reranker_service.rerank(request.question, candidate_dicts, top_k=request.limit or 10)
        sources = [SearchResultItem(**item) for item in reranked_results]
        
        answer = await generation_service.generate_answer(request.question, reranked_results)
        
        return ChatResponse(
            question=request.question,
            answer=answer,
            sources=sources
        )
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat request: {str(e)}"
        )

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status as http_status
from typing import Optional, List
import uuid

from app.api.deps import verify_api_key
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
from app.schemas.ai_workflow import AIWorkflowRequest, AIWorkflowResponse
from app.services.ai_workflow.service import AIWorkflowCompilerService

from app.services.document_processor import DocumentProcessor
from app.services.chunking_strategies.strategy_registry import strategy_registry
from app.services.embedding_service import EmbeddingService
from app.services.vector_db import VectorDBService
from app.services.generation_service import GenerationService
from app.services.reranker import RerankerService
from app.services.metadata_db import metadata_db
from app.services.file_storage import file_storage_service
from app.services.arabic_normalizer import ArabicNormalizer
from app.config.settings import settings

router = APIRouter()

embedding_service = EmbeddingService()
vector_db_service = VectorDBService()
generation_service = GenerationService()
reranker_service = RerankerService()

@router.get("/health", response_model=HealthResponse, status_code=http_status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint verifying Qdrant connectivity, SQLite Metadata DB, Embedding model, Reranker, and LLM status.
    """
    qdrant_health = vector_db_service.check_health()
    embedding_health = embedding_service.check_health()
    llm_health = generation_service.check_health()
    
    docs_list = metadata_db.list_documents()
    is_healthy = qdrant_health.get("status") == "connected"
    overall_status = "healthy" if is_healthy else "degraded"
    
    qdrant_health["mode"] = settings.QDRANT_MODE
    qdrant_health["path"] = settings.QDRANT_PATH
    qdrant_health["total_documents_indexed"] = len(docs_list)

    return HealthResponse(
        status=overall_status,
        qdrant=qdrant_health,
        embedding_model=embedding_health,
        llm_provider=llm_health
    )

@router.get("/documents", dependencies=[Depends(verify_api_key)])
async def list_documents(
    tenant_id: Optional[str] = None,
    category: Optional[str] = None,
    doc_status: Optional[str] = None
):
    """
    Fast $O(1)$ SQLite query returning all indexed documents, categories, chunk counts, and storage paths.
    """
    return metadata_db.list_documents(tenant_id=tenant_id, category=category, status=doc_status)

@router.get("/documents/{article_id}", dependencies=[Depends(verify_api_key)])
async def get_document_details(article_id: str):
    """
    Retrieves document metadata record and extracted Markdown content for a given article_id.
    """
    doc = metadata_db.get_document(article_id)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document with article_id '{article_id}' not found.")
    
    content = file_storage_service.read_document_content(article_id)
    doc["content_markdown"] = content or ""
    return doc

@router.post(
    "/index-document",
    response_model=IndexDocumentResponse,
    status_code=http_status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
)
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
    Extracts text, splits into category-aware chunks, generates embeddings,
    indexes into Qdrant, saves file & content on disk, and logs metadata in SQLite.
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
        tags_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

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
            
        if len(embeddings) > 0:
            vector_size = len(embeddings[0])
            vector_db_service.ensure_collection(vector_size)
            
        # 3. Upsert chunks into Qdrant Vector DB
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

        # 4. Save persistent file structure on disk (original + content.md + metadata.json)
        paths = file_storage_service.save_document(
            article_id=target_article_id,
            filename=filename,
            file_bytes=file_bytes,
            markdown_content=content,
            metadata={
                "title": doc_title,
                "category": cat,
                "tenant_id": tenant,
                "tags": tags_list,
                "status": doc_status,
                "chunks_count": len(chunks)
            }
        )

        # 5. Insert metadata record in SQLite DB
        metadata_db.upsert_document({
            "article_id": target_article_id,
            "title": doc_title,
            "category": cat,
            "tenant_id": tenant,
            "document_type": ext,
            "file_path": paths["file_path"],
            "content_path": paths["content_path"],
            "metadata_path": paths["metadata_path"],
            "chunk_count": len(chunks),
            "status": doc_status
        })
        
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

@router.post(
    "/reindex-document",
    response_model=ReindexDocumentResponse,
    dependencies=[Depends(verify_api_key)],
)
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
    Re-indexes existing article, updating Qdrant vector space, disk files, and SQLite metadata.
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
        tags_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

        content = DocumentProcessor.extract_text(file_bytes, filename)
        chunks = strategy_registry.chunk_document(content, category=cat, metadata={"title": doc_title})
        if not chunks:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="Failed to produce chunks from file."
            )
            
        chunk_texts = [c.chunk_text for c in chunks]
        embeddings = embedding_service.get_embeddings(chunk_texts)
        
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

        paths = file_storage_service.save_document(
            article_id=target_article_id,
            filename=filename,
            file_bytes=file_bytes,
            markdown_content=content,
            metadata={
                "title": doc_title,
                "category": cat,
                "tenant_id": tenant,
                "tags": tags_list,
                "status": doc_status,
                "chunks_count": len(chunks)
            }
        )

        metadata_db.upsert_document({
            "article_id": target_article_id,
            "title": doc_title,
            "category": cat,
            "tenant_id": tenant,
            "document_type": ext,
            "file_path": paths["file_path"],
            "content_path": paths["content_path"],
            "metadata_path": paths["metadata_path"],
            "chunk_count": len(chunks),
            "status": doc_status
        })
        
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

@router.patch(
    "/toggle-status",
    response_model=ToggleStatusResponse,
    dependencies=[Depends(verify_api_key)],
)
async def toggle_status(request: ToggleStatusRequest):
    """
    Updates status ('active' or 'inactive') across Qdrant vectors and SQLite metadata table.
    """
    try:
        vector_db_service.update_article_status(
            article_id=request.article_id,
            status=request.status,
            tenant_id=request.tenant_id
        )
        metadata_db.update_status(article_id=request.article_id, status=request.status)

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

@router.post(
    "/delete-document",
    response_model=DeleteDocumentResponse,
    dependencies=[Depends(verify_api_key)],
)
async def delete_document(request: DeleteDocumentRequest):
    """
    Cascade Delete:
    1. Removes vectors from Qdrant Vector DB.
    2. Deletes metadata record from SQLite DB (documents.db).
    3. Wipes entire disk directory storage/documents/<article_id>/.
    """
    try:
        doc_id = request.document_id
        vector_db_service.delete_document(document_id=doc_id, tenant_id=request.tenant_id)
        metadata_db.delete_document(article_id=doc_id)
        file_storage_service.delete_document_files(article_id=doc_id)

        return DeleteDocumentResponse(
            document_id=doc_id,
            status="deleted"
        )
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error performing cascade deletion: {str(e)}"
        )

@router.post(
    "/search",
    response_model=SearchResponse,
    dependencies=[Depends(verify_api_key)],
)
async def search_documents(request: SearchRequest):
    """
    Performs Hybrid search + Server-side status filter ('active') + Intent score boosting + Reranker scoring.
    """
    try:
        clean_query = ArabicNormalizer.correct_typos(request.query)
        query_vector = embedding_service.get_embedding(clean_query)
        raw_results = vector_db_service.search_collection(
            query_vector=query_vector,
            query_text=clean_query,
            limit=15,
            tenant_id=request.tenant_id,
            filter_tags=request.tags,
            status_filter=request.status_filter or "active",
            target_category=request.category,
            article_ids=request.article_ids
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
            
        reranked_results = reranker_service.rerank(clean_query, candidate_dicts, top_k=request.limit or 10)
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

@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(verify_api_key)],
)
async def chat_with_documents(request: ChatRequest):
    """
    Retrieves active context chunks via Hybrid search + Reranker pipeline and synthesizes answer using LLM.
    """
    try:
        clean_question = ArabicNormalizer.correct_typos(request.question)
        query_vector = embedding_service.get_embedding(clean_question)
        raw_results = vector_db_service.search_collection(
            query_vector=query_vector,
            query_text=clean_question,
            limit=15,
            tenant_id=request.tenant_id,
            filter_tags=request.tags,
            status_filter="active",
            target_category=request.category,
            article_ids=request.article_ids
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

ai_workflow_compiler_service = AIWorkflowCompilerService(
    embedding_service=embedding_service,
    vector_db_service=vector_db_service,
    reranker_service=reranker_service,
)

@router.post(
    "/api/v1/ai/workflows/generate",
    response_model=AIWorkflowResponse,
    status_code=http_status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
)
@router.post(
    "/generate-workflow",
    response_model=AIWorkflowResponse,
    status_code=http_status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
)
async def generate_ai_workflow(request: AIWorkflowRequest):
    """
    AI Workflow Compiler Endpoint:
    Translates non-technical business intent into a fully validated, structural Workflow JSON Definition
    (trigger, nodes, edges, variables, settings). Does NOT persist the workflow to database.
    """
    try:
        response = await ai_workflow_compiler_service.compile_workflow(request)
        return response
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error compiling AI workflow definition: {str(e)}"
        )

# ── AI AGENT NODE ENDPOINTS (Classifier & Generator) ─────────────────────────

from app.schemas.ai_agent_nodes import (
    ClassifierConfigureRequest,
    ClassifierConfigureResponse,
    ClassifierExecuteRequest,
    ClassifierExecuteResponse,
    GeneratorConfigureRequest,
    GeneratorConfigureResponse,
    GeneratorExecuteRequest,
    GeneratorExecuteResponse,
)
from app.services.ai_agent_nodes_service import AIAgentNodesService

ai_agent_nodes_service = AIAgentNodesService()

@router.post(
    "/api/v1/nodes/ai-classifier/configure",
    response_model=ClassifierConfigureResponse,
    status_code=http_status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
)
async def configure_ai_classifier(request: ClassifierConfigureRequest):
    """
    Validates and configures an ai-classifier node dimension rules and settings.
    """
    try:
        return ai_agent_nodes_service.configure_classifier(request.config)
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Error configuring ai-classifier node: {str(e)}"
        )

@router.post(
    "/api/v1/nodes/ai-classifier/execute",
    response_model=ClassifierExecuteResponse,
    status_code=http_status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
)
async def execute_ai_classifier(request: ClassifierExecuteRequest):
    """
    Executes an ai-classifier node on input data and returns classification results with standardized audit record.
    """
    try:
        return await ai_agent_nodes_service.execute_classifier(request)
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error executing ai-classifier node: {str(e)}"
        )

@router.post(
    "/api/v1/nodes/ai-generator/configure",
    response_model=GeneratorConfigureResponse,
    status_code=http_status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
)
async def configure_ai_generator(request: GeneratorConfigureRequest):
    """
    Validates and configures an ai-generator node content type, tone, and template settings.
    """
    try:
        return ai_agent_nodes_service.configure_generator(request.config)
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Error configuring ai-generator node: {str(e)}"
        )

@router.post(
    "/api/v1/nodes/ai-generator/execute",
    response_model=GeneratorExecuteResponse,
    status_code=http_status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
)
async def execute_ai_generator(request: GeneratorExecuteRequest):
    """
    Executes an ai-generator node using template and context data, returning generated text with standardized audit record.
    """
    try:
        return await ai_agent_nodes_service.execute_generator(request)
    except Exception as e:
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error executing ai-generator node: {str(e)}"
        )



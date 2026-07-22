from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from typing import Optional
import uuid

from app.schemas.document import IndexDocumentResponse, DeleteDocumentRequest, DeleteDocumentResponse, SearchRequest, SearchResponse

from app.services.document_processor import DocumentProcessor
from app.services.embedding_service import EmbeddingService
from app.services.vector_db import VectorDBService

router = APIRouter()

# Instantiate singletons for services
embedding_service = EmbeddingService()
vector_db_service = VectorDBService()

@router.post("/index-document", response_model=IndexDocumentResponse, status_code=status.HTTP_201_CREATED)
async def index_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # Comma-separated tags
    document_id: Optional[str] = Form(None)
):
    """
    Extracts text from the uploaded file (PDF, DOCX, TXT), splits it into chunks,
    generates embeddings using the embedding service, and indexes them in Qdrant.
    """
    filename = file.filename or "unknown"
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    
    if ext not in ["pdf", "docx", "txt"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: .{ext}. Supported formats: PDF, DOCX, TXT."
        )
        
    try:
        # Read file contents
        file_bytes = await file.read()
        
        # 1. Extract text
        text = DocumentProcessor.extract_text(file_bytes, filename)
        if not text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to extract text or the file is empty."
            )
            
        # 2. Chunk text
        chunks = DocumentProcessor.split_text(text, chunk_size=500, overlap=50)
        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document content is too short to produce valid text chunks."
            )
            
        # 3. Generate embeddings
        embeddings = embedding_service.get_embeddings(chunks)
        
        # 4. Ingest into Qdrant
        doc_id = document_id or str(uuid.uuid4())
        doc_title = title or filename
        
        # Parse comma-separated tags
        tags_list = []
        if tags:
            tags_list = [t.strip() for t in tags.split(",") if t.strip()]
            
        # Ensure collection exists before inserting points
        if len(embeddings) > 0:
            vector_size = len(embeddings[0])
            vector_db_service.ensure_collection(vector_size)
            
        vector_db_service.upsert_chunks(
            document_id=doc_id,
            title=doc_title,
            tags=tags_list,
            doc_type=ext,
            chunks=chunks,
            embeddings=embeddings
        )
        
        return IndexDocumentResponse(
            document_id=doc_id,
            title=doc_title,
            chunks_count=len(chunks),
            status="indexed"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error indexing document: {str(e)}"
        )

@router.post("/delete-document", response_model=DeleteDocumentResponse)
async def delete_document(request: DeleteDocumentRequest):
    """
    Deletes all vector chunks associated with the given document_id.
    """
    try:
        vector_db_service.delete_document(request.document_id)
        return DeleteDocumentResponse(
            document_id=request.document_id,
            status="deleted"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting document: {str(e)}"
        )

@router.get("/inspect-document/{document_id}")
async def inspect_document(document_id: str):
    """
    Retrieves all indexed text chunks and metadata stored in Qdrant for a given document_id.
    This allows verifying that the text extraction and chunking worked correctly.
    """
    try:
        from qdrant_client.http import models
        from app.config.settings import settings
        
        collection_name = settings.QDRANT_COLLECTION
        
        # Check if collection exists first to avoid 500 error
        try:
            vector_db_service.client.get_collection(collection_name)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Collection '{collection_name}' does not exist yet. Please upload/index a document first to create it."
            )
        
        # Retrieve points matching the document_id filter
        results, _ = vector_db_service.client.scroll(
            collection_name=collection_name,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id)
                    )
                ]
            ),
            limit=100,  # Fetch up to 100 chunks for viewing
            with_payload=True,
            with_vectors=False  # Exclude vector arrays to keep response clean and readable
        )
        
        if not results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No chunks found for document_id: {document_id}"
            )
            
        chunks = []
        for point in results:
            payload = point.payload or {}
            chunks.append({
                "point_id": point.id,
                "title": payload.get("title"),
                "tags": payload.get("tags"),
                "chunk_text": payload.get("chunk_text")
            })
            
        return {
            "document_id": document_id,
            "total_chunks": len(chunks),
            "chunks": chunks
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error inspecting document: {str(e)}"
        )

@router.post("/search", response_model=SearchResponse)
async def search_documents(request: SearchRequest):
    """
    Given a query, generates its embedding and retrieves the top-K similar chunks from Qdrant.
    """
    try:
        # Generate query embedding
        query_vector = embedding_service.get_embedding(request.query)
        
        # Search Qdrant
        raw_results = vector_db_service.search_collection(
            query_vector=query_vector,
            limit=request.limit or 5,
            filter_tags=request.tags
        )
        
        # Format results
        formatted_results = []
        for point in raw_results:
            payload = point.payload or {}
            formatted_results.append({
                "chunk_text": payload.get("chunk_text", ""),
                "title": payload.get("title", "Untitled"),
                "document_id": payload.get("document_id", ""),
                "tags": payload.get("tags", []),
                "score": float(point.score)
            })
            
        return {
            "query": request.query,
            "results": formatted_results
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error performing similarity search: {str(e)}"
        )



from qdrant_client import QdrantClient
from qdrant_client.http import models
from app.config.settings import settings
from typing import List, Optional
import uuid

class VectorDBService:
    def __init__(self):
        url = settings.QDRANT_URL
        if url.startswith("http://") or url.startswith("https://"):
            self.client = QdrantClient(url=url)
        elif url == ":memory:":
            self.client = QdrantClient(location=":memory:")
        else:
            self.client = QdrantClient(path=url)
            
    def ensure_collection(self, vector_size: int):
        """
        Ensures the target Qdrant collection exists. If not, it creates it
        configured with Cosine similarity and the correct vector size.
        """
        collection_name = settings.QDRANT_COLLECTION
        try:
            self.client.get_collection(collection_name)
        except Exception:
            # Collection does not exist, let's create it
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                )
            )
            
    def upsert_chunks(
        self, 
        document_id: str, 
        title: str, 
        tags: List[str], 
        doc_type: str, 
        chunks: List[str], 
        embeddings: List[List[float]]
    ):
        """
        Upserts multiple text chunks and their embeddings into the Qdrant collection.
        Each chunk is associated with metadata for the document.
        """
        collection_name = settings.QDRANT_COLLECTION
        points = []
        
        for i, (chunk_text, vector) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "document_id": document_id,
                        "title": title,
                        "tags": tags,
                        "document_type": doc_type,
                        "chunk_text": chunk_text
                    }
                )
            )
            
        self.client.upsert(
            collection_name=collection_name,
            points=points
        )
        
    def delete_document(self, document_id: str):
        """
        Deletes all vector points associated with the specified document_id.
        """
        collection_name = settings.QDRANT_COLLECTION
        self.client.delete(
            collection_name=collection_name,
            points_selector=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id)
                    )
                ]
            )
        )
        
    def search_collection(
        self, 
        query_vector: List[float], 
        limit: int = 5, 
        filter_tags: Optional[List[str]] = None
    ) -> List[models.ScoredPoint]:
        """
        Queries Qdrant using cosine similarity, optionally filtering by tags.
        """
        collection_name = settings.QDRANT_COLLECTION
        
        query_filter = None
        if filter_tags:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="tags",
                        match=models.MatchAny(any=filter_tags)
                    )
                ]
            )
            
        results = self.client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=limit,
            query_filter=query_filter
        )
        return results.points

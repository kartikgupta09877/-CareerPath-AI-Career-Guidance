import logging
from typing import List, Dict, Any, Optional
from app.rag.embedder import embedder
from app.core.vector_store import vector_store

logger = logging.getLogger(__name__)

class Retriever:
    def retrieve(
        self,
        query: str,
        user_id: str,
        document_id: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        document_type: Optional[str] = None,
        top_k: int = 6
    ) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []

        # 1. Embed query
        query_vector = embedder.embed_query(query)

        # 2. Vector search in Qdrant
        selected_ids = document_ids or ([document_id] if document_id else [])
        if not selected_ids:
            return vector_store.search(
                query_vector=query_vector,
                user_id=user_id,
                document_type=document_type,
                top_k=top_k
            )

        # The vector-store abstraction supports a single document filter. Query each
        # selected document so chat's documented multi-document mode is honored.
        results = []
        for selected_id in dict.fromkeys(selected_ids):
            results.extend(vector_store.search(
                query_vector=query_vector,
                user_id=user_id,
                document_id=selected_id,
                document_type=document_type,
                top_k=top_k
            ))
        return sorted(results, key=lambda result: result.get("_score", 0.0), reverse=True)[:top_k]

retriever = Retriever()

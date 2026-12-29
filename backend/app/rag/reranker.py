import logging
import re
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class Reranker:
    def rerank(self, query: str, chunks: List[Dict[str, Any]], top_k: int = 4) -> List[Dict[str, Any]]:
        if not chunks:
            return []

        query_terms = set(re.findall(r'\w+', query.lower()))
        
        scored_chunks = []
        for chunk in chunks:
            vector_score = chunk.get("_score", 0.5)
            text = chunk.get("text", "").lower()
            
            # Simple term frequency overlap score
            text_terms = set(re.findall(r'\w+', text))
            if query_terms:
                overlap = len(query_terms.intersection(text_terms)) / len(query_terms)
            else:
                overlap = 0.0

            # Combined score (70% vector similarity, 30% keyword overlap)
            final_score = (vector_score * 0.7) + (overlap * 0.3)
            chunk_copy = dict(chunk)
            chunk_copy["_rerank_score"] = round(final_score, 4)
            scored_chunks.append(chunk_copy)

        # Sort descending by rerank score
        scored_chunks.sort(key=lambda x: x["_rerank_score"], reverse=True)
        return scored_chunks[:top_k]

reranker = Reranker()

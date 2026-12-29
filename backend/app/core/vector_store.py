import logging
import uuid
import math
from typing import List, Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

def to_valid_uuid(val: str) -> str:
    try:
        return str(uuid.UUID(val))
    except Exception:
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, str(val)))

class InMemoryVectorDB:
    def __init__(self):
        self.points: Dict[str, Dict[str, Any]] = {}

    def upsert(self, vectors: List[List[float]], payloads: List[Dict[str, Any]], ids: List[str]):
        for v_id, vec, payload in zip(ids, vectors, payloads):
            self.points[v_id] = {
                "id": v_id,
                "vector": vec,
                "payload": payload
            }

    def search(self, query_vector: List[float], user_id: str, document_id: Optional[str] = None, document_type: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        def cosine_similarity(v1: List[float], v2: List[float]) -> float:
            dot = sum(a * b for a, b in zip(v1, v2))
            norm1 = math.sqrt(sum(a * a for a in v1)) or 1.0
            norm2 = math.sqrt(sum(b * b for b in v2)) or 1.0
            return dot / (norm1 * norm2)

        results = []
        for item in self.points.values():
            payload = item["payload"]
            if payload.get("user_id") != user_id:
                continue
            if document_id and payload.get("document_id") != document_id:
                continue
            if document_type and payload.get("document_type") != document_type:
                continue

            score = cosine_similarity(query_vector, item["vector"])
            c_payload = dict(payload)
            c_payload["_score"] = float(score)
            c_payload["_vector_id"] = item["id"]
            results.append(c_payload)

        results.sort(key=lambda x: x["_score"], reverse=True)
        return results[:top_k]

    def delete(self, user_id: str, document_id: str):
        to_del = [k for k, v in self.points.items() if v["payload"].get("user_id") == user_id and v["payload"].get("document_id") == document_id]
        for k in to_del:
            del self.points[k]

    def count(self, user_id: Optional[str] = None) -> int:
        if user_id:
            return sum(1 for v in self.points.values() if v["payload"].get("user_id") == user_id)
        return len(self.points)

class VectorStoreManager:
    def __init__(self):
        self.client = None
        self.fallback_db = InMemoryVectorDB()
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.vector_size = 384
        self._init_qdrant()

    def _init_qdrant(self):
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.http import models as qmodels
            self.qmodels = qmodels
            if settings.QDRANT_URL:
                self.client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
            else:
                self.client = QdrantClient(":memory:")
            
            collections = [c.name for c in self.client.get_collections().collections]
            if self.collection_name not in collections:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=qmodels.VectorParams(
                        size=self.vector_size,
                        distance=qmodels.Distance.COSINE
                    )
                )
        except Exception as e:
            logger.warning(f"Qdrant client unavailable ({e}). Using robust built-in vector search engine.")
            self.client = None

    def upsert_chunks(self, vectors: List[List[float]], payloads: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> bool:
        if not vectors or not payloads:
            return True
        point_ids = [to_valid_uuid(p_id) for p_id in (ids or [str(uuid.uuid4()) for _ in range(len(vectors))])]

        if self.client:
            try:
                points = [
                    self.qmodels.PointStruct(id=p_id, vector=vec, payload=pay)
                    for p_id, vec, pay in zip(point_ids, vectors, payloads)
                ]
                self.client.upsert(collection_name=self.collection_name, points=points)
                return True
            except Exception as e:
                logger.error(f"Qdrant upsert error: {e}")

        self.fallback_db.upsert(vectors, payloads, point_ids)
        return True

    def search(
        self,
        query_vector: List[List[float]] | List[float],
        user_id: str,
        document_id: Optional[str] = None,
        document_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        vector = query_vector[0] if isinstance(query_vector[0], list) else query_vector

        if self.client:
            try:
                must_filters = [self.qmodels.FieldCondition(key="user_id", match=self.qmodels.MatchValue(value=user_id))]
                if document_id:
                    must_filters.append(self.qmodels.FieldCondition(key="document_id", match=self.qmodels.MatchValue(value=document_id)))
                if document_type:
                    must_filters.append(self.qmodels.FieldCondition(key="document_type", match=self.qmodels.MatchValue(value=document_type)))

                q_filter = self.qmodels.Filter(must=must_filters)
                
                # Check for query_points or search in qdrant-client
                if hasattr(self.client, 'query_points'):
                    res = self.client.query_points(
                        collection_name=self.collection_name,
                        query=vector,
                        query_filter=q_filter,
                        limit=top_k
                    )
                    results = res.points
                else:
                    results = self.client.search(
                        collection_name=self.collection_name,
                        query_vector=vector,
                        query_filter=q_filter,
                        limit=top_k
                    )

                hits = []
                for hit in results:
                    payload = hit.payload or {}
                    payload["_score"] = float(hit.score)
                    payload["_vector_id"] = str(hit.id)
                    hits.append(payload)
                return hits
            except Exception as e:
                logger.error(f"Qdrant search error: {e}")

        return self.fallback_db.search(vector, user_id, document_id, document_type, top_k)

    def delete_document_chunks(self, user_id: str, document_id: str) -> bool:
        if self.client:
            try:
                self.client.delete(
                    collection_name=self.collection_name,
                    points_selector=self.qmodels.FilterSelector(
                        filter=self.qmodels.Filter(
                            must=[
                                self.qmodels.FieldCondition(key="user_id", match=self.qmodels.MatchValue(value=user_id)),
                                self.qmodels.FieldCondition(key="document_id", match=self.qmodels.MatchValue(value=document_id))
                            ]
                        )
                    )
                )
            except Exception:
                pass
        self.fallback_db.delete(user_id, document_id)
        return True

    def count_chunks(self, user_id: Optional[str] = None) -> int:
        if self.client:
            try:
                if user_id:
                    res = self.client.count(
                        collection_name=self.collection_name,
                        count_filter=self.qmodels.Filter(
                            must=[self.qmodels.FieldCondition(key="user_id", match=self.qmodels.MatchValue(value=user_id))]
                        )
                    )
                else:
                    res = self.client.count(collection_name=self.collection_name)
                return res.count
            except Exception:
                pass
        return self.fallback_db.count(user_id)

vector_store = VectorStoreManager()

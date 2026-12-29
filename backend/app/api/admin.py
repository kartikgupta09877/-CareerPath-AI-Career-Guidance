import time
import logging
from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import get_current_user
from app.models.schemas import SystemStatusResponse, RetrievalTestRequest, RetrievalTestResponse
from app.core.config import settings
from app.core.database import db
from app.core.vector_store import vector_store
from app.rag.retriever import retriever

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["Admin Debugging"])

@router.get("/status", response_model=SystemStatusResponse)
async def get_system_status(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    
    total_docs = await db.count("documents", {"user_id": user_id})
    total_users = await db.count("users", {})
    total_convs = await db.count("conversations", {"user_id": user_id})
    total_chunks = vector_store.count_chunks(user_id=user_id)

    return SystemStatusResponse(
        backend_status="healthy",
        database="Connected (MongoDB / Local Store)",
        vector_store=f"Qdrant ({'Remote' if settings.QDRANT_URL else 'In-Memory/Local'})",
        total_documents=total_docs,
        total_chunks=total_chunks,
        total_users=total_users,
        total_conversations=total_convs,
        embedding_model=settings.EMBEDDING_MODEL,
        llm_model=settings.LLM_MODEL
    )

@router.post("/retrieval-test", response_model=RetrievalTestResponse)
async def test_retrieval(payload: RetrievalTestRequest, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    
    start_time = time.time()
    results = retriever.retrieve(query=payload.query, user_id=user_id, top_k=payload.top_k)
    latency_ms = (time.time() - start_time) * 1000

    clean_results = []
    for r in results:
        clean_results.append({
            "filename": r.get("filename"),
            "page_number": r.get("page_number"),
            "chunk_id": r.get("chunk_id"),
            "score": round(float(r.get("_score", 0.0)), 4),
            "snippet": r.get("text", "")[:250] + "...",
            "document_type": r.get("document_type")
        })

    return RetrievalTestResponse(
        query=payload.query,
        chunks_found=len(results),
        results=clean_results,
        latency_ms=round(latency_ms, 2)
    )

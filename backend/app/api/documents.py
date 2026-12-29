import os
import re
import uuid
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from app.api.auth import get_current_user
from app.models.schemas import DocumentResponse, DocumentDetailResponse, DocumentChunkSchema
from app.core.config import settings
from app.core.database import db
from app.core.vector_store import vector_store
from app.rag.chunker import document_chunker
from app.rag.embedder import embedder

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "md"}

async def process_document_background(doc_id: str, file_path: str, user_id: str, filename: str, doc_type: str):
    """Core RAG Ingestion Pipeline: Parse -> Chunk -> Embed -> Qdrant Index"""
    try:
        await db.update_one("documents", {"id": doc_id}, {"status": "Processing"})

        chunks = document_chunker.chunk_document(
            file_path=file_path,
            user_id=user_id,
            document_id=doc_id,
            filename=filename,
            document_type=doc_type
        )

        if not chunks:
            await db.update_one("documents", {"id": doc_id}, {
                "status": "Failed",
                "error_message": "Could not extract readable text from document"
            })
            return

        texts = [c["text"] for c in chunks]
        embeddings = embedder.embed_texts(texts)

        vector_store.upsert_chunks(
            vectors=embeddings,
            payloads=chunks,
            ids=[c["chunk_id"] for c in chunks]
        )

        await db.update_one("documents", {"id": doc_id}, {
            "status": "Indexed",
            "chunk_count": len(chunks),
            "chunks": chunks
        })

        logger.info(f"Successfully processed & indexed document {filename} ({len(chunks)} chunks)")
    except Exception as e:
        logger.error(f"Error processing document {doc_id}: {e}")
        await db.update_one("documents", {"id": doc_id}, {
            "status": "Failed",
            "error_message": str(e)
        })

async def reindex_all_documents() -> int:
    """Re-embed and re-index persisted chunks into the (in-memory) vector store on startup.

    The vector store (Qdrant :memory: or the built-in fallback) does not survive a
    process restart, but chunk payloads are persisted inside each document record.
    Without this, previously-uploaded documents would show as 'Indexed' yet return
    zero chunks after a restart, breaking RAG retrieval. This restores them so that
    document-scoped retrieval works reliably across restarts. Non-fatal on error.
    """
    reindexed = 0
    try:
        docs = await db.find_many("documents", {}, sort_key="created_at", reverse=False, limit=100000)
        for d in docs:
            chunks = d.get("chunks") or []
            if not chunks:
                continue
            texts = [c.get("text", "") for c in chunks]
            if not any(texts):
                continue
            embeddings = embedder.embed_texts(texts)
            vector_store.upsert_chunks(
                vectors=embeddings,
                payloads=chunks,
                ids=[c.get("chunk_id") for c in chunks]
            )
            reindexed += 1
        if reindexed:
            logger.info(f"Startup re-index complete: restored vectors for {reindexed} document(s).")
    except Exception as e:
        logger.warning(f"Startup re-index skipped due to error: {e}")
    return reindexed

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("general"),
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    filename = file.filename or "uploaded_file.txt"
    # A browser normally sends only a basename, but clients can submit arbitrary
    # multipart names. Keep the stored file inside UPLOAD_DIR on every platform.
    filename = os.path.basename(filename.replace("\\", "/")).replace("\x00", "")
    filename = re.sub(r"[^A-Za-z0-9._ -]", "_", filename).strip(" .") or "uploaded_file.txt"
    ext = filename.split(".")[-1].lower() if "." in filename else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type .{ext}. Allowed: PDF, DOCX, TXT, MD")

    doc_id = str(uuid.uuid4())
    saved_filename = f"{doc_id}_{filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, saved_filename)

    content = await file.read(settings.MAX_UPLOAD_SIZE_BYTES + 1)
    file_size = len(content)

    if file_size == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty (0 bytes). Please select a valid file.")
    if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds the {settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB limit."
        )

    with open(file_path, "wb") as f:
        f.write(content)

    doc_record = {
        "id": doc_id,
        "user_id": user_id,
        "filename": filename,
        "saved_filename": saved_filename,
        "file_path": file_path,
        "file_type": ext,
        "document_type": document_type,
        "file_size": file_size,
        "status": "Uploading",
        "chunk_count": 0,
        "chunks": []
    }

    await db.insert_one("documents", doc_record)

    await process_document_background(doc_id, file_path, user_id, filename, document_type)

    updated_doc = await db.find_one("documents", {"id": doc_id})
    if not updated_doc:
        updated_doc = doc_record

    return DocumentResponse(
        id=doc_id,
        user_id=user_id,
        filename=filename,
        file_type=ext,
        document_type=document_type,
        file_size=file_size,
        status=updated_doc.get("status", "Indexed"),
        chunk_count=updated_doc.get("chunk_count", 0),
        upload_date=updated_doc.get("created_at", datetime.utcnow().isoformat()),
        error_message=updated_doc.get("error_message")
    )

@router.get("", response_model=List[DocumentResponse])
async def list_documents(
    document_type: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    query = {"user_id": user_id}
    if document_type and document_type != "all":
        query["document_type"] = document_type

    docs = await db.find_many("documents", query, sort_key="created_at", reverse=True)
    
    if search:
        s_lower = search.lower()
        docs = [d for d in docs if s_lower in d.get("filename", "").lower()]

    return [
        DocumentResponse(
            id=d["id"],
            user_id=user_id,
            filename=d["filename"],
            file_type=d["file_type"],
            document_type=d["document_type"],
            file_size=d["file_size"],
            status=d.get("status", "Indexed"),
            chunk_count=d.get("chunk_count", 0),
            upload_date=d.get("created_at", ""),
            error_message=d.get("error_message")
        )
        for d in docs
    ]

@router.get("/{doc_id}", response_model=DocumentDetailResponse)
async def get_document_detail(doc_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    doc = await db.find_one("documents", {"id": doc_id, "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    chunks_data = [
        DocumentChunkSchema(
            chunk_id=c.get("chunk_id", ""),
            document_id=doc_id,
            filename=doc["filename"],
            page_number=c.get("page_number"),
            text=c.get("text", ""),
            chunk_index=c.get("chunk_index", 0)
        )
        for c in doc.get("chunks", [])
    ]

    return DocumentDetailResponse(
        id=doc["id"],
        user_id=user_id,
        filename=doc["filename"],
        file_type=doc["file_type"],
        document_type=doc["document_type"],
        file_size=doc["file_size"],
        status=doc.get("status", "Indexed"),
        chunk_count=doc.get("chunk_count", 0),
        upload_date=doc.get("created_at", ""),
        error_message=doc.get("error_message"),
        chunks=chunks_data
    )

@router.delete("/{doc_id}")
async def delete_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    doc = await db.find_one("documents", {"id": doc_id, "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    vector_store.delete_document_chunks(user_id=user_id, document_id=doc_id)

    try:
        if os.path.exists(doc.get("file_path", "")):
            os.remove(doc["file_path"])
    except Exception as e:
        logger.warning(f"Error removing file from disk: {e}")

    await db.delete_one("documents", {"id": doc_id, "user_id": user_id})
    return {"message": "Document and associated vectors deleted successfully"}

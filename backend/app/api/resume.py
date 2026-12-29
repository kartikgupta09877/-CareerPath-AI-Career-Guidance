import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from app.api.auth import get_current_user
from app.models.schemas import ResumeAnalysisResponse
from app.core.database import db
from app.services.resume_service import resume_service
from app.rag.chunker import extract_text_with_pages

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/resume", tags=["Resume"])

@router.post("/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(document_id: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    
    # 1. Find user's resume document
    if document_id:
        doc = await db.find_one("documents", {"id": document_id, "user_id": user_id})
    else:
        doc = await db.find_one("documents", {"user_id": user_id, "document_type": "resume"})

    if not doc:
        # Fallback to most recent document if no explicit resume doc
        docs = await db.find_many("documents", {"user_id": user_id}, sort_key="created_at", reverse=True, limit=1)
        doc = docs[0] if docs else None

    if not doc:
        raise HTTPException(status_code=400, detail="No resume document found. Please upload a resume first.")

    # 2. Extract full text from document
    pages = extract_text_with_pages(doc["file_path"], doc["file_type"])
    full_text = "\n".join([p[1] for p in pages])

    # 3. Perform analysis
    parsed = resume_service.analyze_resume_text(full_text, doc["filename"])
    
    analysis_record = {
        "user_id": user_id,
        "document_id": doc["id"],
        "filename": doc["filename"],
        "skills": parsed.get("skills", []),
        "education": parsed.get("education", []),
        "projects": parsed.get("projects", []),
        "experience": parsed.get("experience", []),
        "certifications": parsed.get("certifications", []),
        "achievements": parsed.get("achievements", []),
        "technologies": parsed.get("technologies", [])
    }

    # Store analysis record
    existing = await db.find_one("resumes", {"user_id": user_id})
    if existing:
        await db.update_one("resumes", {"user_id": user_id}, analysis_record)
        analysis_record["id"] = existing["id"]
        analysis_record["created_at"] = existing.get("created_at", "")
    else:
        created = await db.insert_one("resumes", analysis_record)
        analysis_record["id"] = str(created["_id"])
        analysis_record["created_at"] = created.get("created_at", "")

    return ResumeAnalysisResponse(**analysis_record)

@router.get("/parsed", response_model=Optional[ResumeAnalysisResponse])
async def get_parsed_resume(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    resume = await db.find_one("resumes", {"user_id": user_id})
    if not resume:
        return None
    return ResumeAnalysisResponse(
        id=resume.get("id"),
        user_id=user_id,
        filename=resume.get("filename", "Resume"),
        skills=resume.get("skills", []),
        education=resume.get("education", []),
        projects=resume.get("projects", []),
        experience=resume.get("experience", []),
        certifications=resume.get("certifications", []),
        achievements=resume.get("achievements", []),
        technologies=resume.get("technologies", []),
        created_at=resume.get("created_at", "")
    )

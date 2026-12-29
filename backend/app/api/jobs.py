import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import get_current_user
from app.models.schemas import JobAnalysisRequest, JobAnalysisResponse
from app.core.database import db
from app.services.job_service import job_service
from app.rag.chunker import extract_text_with_pages

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

@router.post("/analyze", response_model=JobAnalysisResponse)
async def analyze_job(payload: JobAnalysisRequest, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    
    job_text = payload.job_text or ""
    title = payload.job_title or "Target Job Description"

    if payload.document_id:
        doc = await db.find_one("documents", {"id": payload.document_id, "user_id": user_id})
        if doc:
            pages = extract_text_with_pages(doc["file_path"], doc["file_type"])
            job_text = "\n".join([p[1] for p in pages])
            title = doc["filename"]

    if not job_text.strip():
        # Fallback to recent job_description doc if available
        docs = await db.find_many("documents", {"user_id": user_id, "document_type": "job_description"}, limit=1)
        if docs:
            pages = extract_text_with_pages(docs[0]["file_path"], docs[0]["file_type"])
            job_text = "\n".join([p[1] for p in pages])
            title = docs[0]["filename"]

    if not job_text.strip():
        raise HTTPException(status_code=400, detail="Please provide a job description text or select a valid job document.")

    parsed = job_service.analyze_job_text(job_text, title)

    record = {
        "user_id": user_id,
        "title": parsed.get("title", title),
        "required_skills": parsed.get("required_skills", []),
        "preferred_skills": parsed.get("preferred_skills", []),
        "experience_requirements": parsed.get("experience_requirements", ""),
        "education_requirements": parsed.get("education_requirements", ""),
        "technologies": parsed.get("technologies", []),
        "responsibilities": parsed.get("responsibilities", [])
    }

    created = await db.insert_one("jobs", record)
    record["id"] = str(created["_id"])
    record["created_at"] = created.get("created_at", "")

    return JobAnalysisResponse(**record)

@router.get("/parsed", response_model=Optional[JobAnalysisResponse])
async def get_latest_parsed_job(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    jobs = await db.find_many("jobs", {"user_id": user_id}, sort_key="created_at", reverse=True, limit=1)
    if not jobs:
        return None
    j = jobs[0]
    return JobAnalysisResponse(
        id=j.get("id"),
        user_id=user_id,
        title=j.get("title", "Job Description"),
        required_skills=j.get("required_skills", []),
        preferred_skills=j.get("preferred_skills", []),
        experience_requirements=j.get("experience_requirements", ""),
        education_requirements=j.get("education_requirements", ""),
        technologies=j.get("technologies", []),
        responsibilities=j.get("responsibilities", []),
        created_at=j.get("created_at", "")
    )

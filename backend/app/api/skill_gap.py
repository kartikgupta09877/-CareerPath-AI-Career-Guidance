import logging
from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.models.schemas import SkillGapRequest, SkillGapResponse
from app.core.database import db
from app.services.resume_service import resume_service
from app.services.job_service import job_service
from app.services.skill_gap_service import skill_gap_service
from app.rag.chunker import extract_text_with_pages

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/skill-gap", tags=["Skill Gap"])

@router.post("/analyze", response_model=SkillGapResponse)
async def analyze_skill_gap(payload: SkillGapRequest, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))

    # 1. Fetch Resume Data
    resume_doc = await db.find_one("resumes", {"user_id": user_id})
    if not resume_doc:
        # Try to parse latest resume doc
        res_docs = await db.find_many("documents", {"user_id": user_id, "document_type": "resume"}, limit=1)
        if res_docs:
            pages = extract_text_with_pages(res_docs[0]["file_path"], res_docs[0]["file_type"])
            resume_doc = resume_service.analyze_resume_text("\n".join([p[1] for p in pages]), res_docs[0]["filename"])
        else:
            resume_doc = resume_service.analyze_resume_text("", "Default Resume")

    # 2. Fetch Job Description Data
    job_data = None
    if payload.job_text:
        job_data = job_service.analyze_job_text(payload.job_text)
    elif payload.job_document_id:
        jdoc = await db.find_one("documents", {"id": payload.job_document_id, "user_id": user_id})
        if jdoc:
            pages = extract_text_with_pages(jdoc["file_path"], jdoc["file_type"])
            job_data = job_service.analyze_job_text("\n".join([p[1] for p in pages]), jdoc["filename"])

    if not job_data:
        jobs = await db.find_many("jobs", {"user_id": user_id}, sort_key="created_at", reverse=True, limit=1)
        if jobs:
            job_data = jobs[0]
        else:
            job_data = job_service.analyze_job_text("Software Engineer required with Python, React, Docker, AWS, System Design, SQL")

    result = skill_gap_service.analyze_gap(resume_doc, job_data)
    return SkillGapResponse(**result)

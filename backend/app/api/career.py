import logging
import os
import textwrap
from datetime import datetime
from typing import Any, Dict, List

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.api.auth import get_current_user
from app.core.config import settings
from app.core.database import db
from app.models.schemas import (
    ApplicationCreate, ApplicationDocumentRequest, ApplicationResponse, ApplicationUpdate,
    CareerAgentRequest, CareerAgentResponse, GeneratedDocumentResponse, JobListingCreate,
    JobListingResponse, JobMatchResponse, JobSearchRequest, MockInterviewAnswerRequest,
    MockInterviewFeedbackResponse, MockInterviewStartRequest, MockInterviewStartResponse, RoadmapResponse,
    NotificationResponse, ProfileResponse, ProfileUpdate, JobDiscoveryRequest,
)
from app.services.career_service import career_service, extract_skills

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/career", tags=["CareerPath 2.0"])

APPLICATION_STATUSES = {"Saved", "Preparing", "Ready to Apply", "Applied", "Assessment", "Interview", "Selected", "Rejected"}


def _user_id(user: dict) -> str:
    return str(user.get("id") or user.get("_id"))


def _listing_response(document: dict) -> JobListingResponse:
    return JobListingResponse(
        id=document["id"], user_id=document["user_id"], title=document["title"], company=document["company"],
        description=document["description"], location=document.get("location"), salary=document.get("salary"),
        experience_level=document.get("experience_level"), employment_type=document.get("employment_type"),
        application_url=document.get("application_url"), posted_date=document.get("posted_date"),
        expiration_date=document.get("expiration_date"), external_id=document.get("external_id"),
        required_skills=document.get("required_skills", []), preferred_skills=document.get("preferred_skills", []),
        created_at=document.get("created_at", ""),
    )


async def _create_reminder_notification(user_id: str, application: dict, job: dict) -> None:
    follow_up = application.get("follow_up_date")
    if not follow_up:
        return
    await db.insert_one("notifications", {
        "user_id": user_id,
        "title": f"Follow up: {job.get('title', 'application')}",
        "message": f"Follow up with {job.get('company', 'the company')} about your application.",
        "type": "follow_up",
        "scheduled_for": follow_up,
        "read": False,
        "application_id": application.get("id"),
    })


async def _create_listing(payload: JobListingCreate, user_id: str) -> dict:
    duplicate_query = {"user_id": user_id, "external_id": payload.external_id} if payload.external_id else {
        "user_id": user_id, "application_url": payload.application_url,
    }
    if (payload.external_id or payload.application_url) and await db.find_one("job_listings", duplicate_query):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This job already exists in your saved listings.")
    record = payload.model_dump()
    record.update({
        "user_id": user_id,
        "required_skills": extract_skills(payload.description),
        "preferred_skills": [],
        "source": "user_or_authorized_feed",
    })
    return await db.insert_one("job_listings", record)


@router.post("/jobs", response_model=JobListingResponse, status_code=status.HTTP_201_CREATED)
async def save_job(payload: JobListingCreate, current_user: dict = Depends(get_current_user)):
    return _listing_response(await _create_listing(payload, _user_id(current_user)))


@router.post("/jobs/search", response_model=List[JobListingResponse])
async def search_saved_jobs(payload: JobSearchRequest, current_user: dict = Depends(get_current_user)):
    jobs = await db.find_many("job_listings", {"user_id": _user_id(current_user)}, sort_key="posted_date", reverse=True, limit=payload.limit)
    needle = (payload.query or "").lower().strip()
    filtered = [job for job in jobs if not needle or needle in " ".join([
        job.get("title", ""), job.get("company", ""), job.get("description", ""), " ".join(job.get("required_skills", []))
    ]).lower()]
    if payload.location:
        filtered = [job for job in filtered if payload.location.lower() in (job.get("location") or "").lower()]
    if payload.experience_level:
        filtered = [job for job in filtered if payload.experience_level.lower() == (job.get("experience_level") or "").lower()]
    if payload.employment_type:
        filtered = [job for job in filtered if payload.employment_type.lower() == (job.get("employment_type") or "").lower()]
    return [_listing_response(job) for job in filtered]


@router.post("/jobs/discover", response_model=List[JobListingResponse])
async def discover_jobs(current_user: dict = Depends(get_current_user)):
    """Import jobs only from an explicitly configured authorized JSON feed."""
    if not settings.JOB_FEED_URL:
        raise HTTPException(status_code=503, detail="No authorized job feed is configured. Set JOB_FEED_URL to a permitted JSON API or feed.")
    headers = {"Authorization": f"Bearer {settings.JOB_FEED_API_KEY}"} if settings.JOB_FEED_API_KEY else {}
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(settings.JOB_FEED_URL, headers=headers)
            response.raise_for_status()
            data = response.json()
    except Exception as exc:
        logger.warning("Authorized job feed unavailable: %s", exc)
        raise HTTPException(status_code=502, detail="The authorized job feed could not be reached.") from exc
    items = data if isinstance(data, list) else data.get("jobs", data.get("items", data.get("results", [])))
    if not isinstance(items, list):
        raise HTTPException(status_code=502, detail="The authorized job feed returned an unsupported response format.")
    saved = []
    for item in items[:100]:
        try:
            listing = JobListingCreate(
                title=item.get("title") or item.get("job_title"), company=item.get("company") or item.get("company_name"),
                description=item.get("description") or item.get("job_description"), location=item.get("location"),
                salary=item.get("salary"), experience_level=item.get("experience_level"), employment_type=item.get("employment_type"),
                application_url=item.get("application_url") or item.get("url"), posted_date=item.get("posted_date"),
                expiration_date=item.get("expiration_date"), external_id=str(item.get("id")) if item.get("id") else None,
            )
            saved.append(_listing_response(await _create_listing(listing, _user_id(current_user))))
        except HTTPException:
            continue
        except Exception:
            continue
    return saved


@router.post("/jobs/discover/adzuna", response_model=List[JobListingResponse])
async def discover_adzuna_jobs(payload: JobDiscoveryRequest, current_user: dict = Depends(get_current_user)):
    """Fetch from Adzuna's documented API using credentials held only in environment variables."""
    if not settings.ADZUNA_APP_ID or not settings.ADZUNA_APP_KEY:
        raise HTTPException(status_code=503, detail="Adzuna is not configured. Set ADZUNA_APP_ID and ADZUNA_APP_KEY in the backend environment.")
    country = (payload.country or settings.ADZUNA_COUNTRY).lower()
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{payload.page}"
    params = {"app_id": settings.ADZUNA_APP_ID, "app_key": settings.ADZUNA_APP_KEY, "what": payload.query, "results_per_page": 20, "content-type": "application/json"}
    if payload.location:
        params["where"] = payload.location
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, params=params, headers={"Accept": "application/json"})
            response.raise_for_status()
            results = response.json().get("results", [])
    except Exception as exc:
        logger.warning("Adzuna request failed: %s", exc)
        raise HTTPException(status_code=502, detail="Adzuna could not be reached or rejected the configured credentials.") from exc
    saved = []
    for item in results:
        try:
            salary_min, salary_max = item.get("salary_min"), item.get("salary_max")
            salary = f"{salary_min:g} - {salary_max:g}" if isinstance(salary_min, (int, float)) and isinstance(salary_max, (int, float)) else None
            listing = JobListingCreate(
                title=item.get("title", ""), company=(item.get("company") or {}).get("display_name", "Unknown company"),
                description=item.get("description", ""), location=(item.get("location") or {}).get("display_name"), salary=salary,
                employment_type=item.get("contract_time") or item.get("contract_type"), application_url=item.get("redirect_url"),
                posted_date=item.get("created"), external_id=f"adzuna:{item.get('id')}",
            )
            saved.append(_listing_response(await _create_listing(listing, _user_id(current_user))))
        except (HTTPException, ValueError):
            continue
    return saved


@router.get("/jobs/{job_id}", response_model=JobListingResponse)
async def get_job(job_id: str, current_user: dict = Depends(get_current_user)):
    job = await db.find_one("job_listings", {"id": job_id, "user_id": _user_id(current_user)})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _listing_response(job)


@router.post("/jobs/{job_id}/match", response_model=JobMatchResponse)
async def match_job(job_id: str, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    job = await db.find_one("job_listings", {"id": job_id, "user_id": user_id})
    resume = await db.find_one("resumes", {"user_id": user_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not resume:
        raise HTTPException(status_code=400, detail="Analyze a resume before generating job matches.")
    result = career_service.match_job(resume, job)
    existing = await db.find_one("job_matches", {"user_id": user_id, "job_id": job_id})
    record = {"user_id": user_id, "job_id": job_id, **result}
    if existing:
        await db.update_one("job_matches", {"id": existing["id"], "user_id": user_id}, record)
        record["id"] = existing["id"]
    else:
        record = await db.insert_one("job_matches", record)
    return JobMatchResponse(id=record["id"], job_id=job_id, **result)


@router.get("/matches", response_model=List[JobMatchResponse])
async def list_matches(current_user: dict = Depends(get_current_user)):
    matches = await db.find_many("job_matches", {"user_id": _user_id(current_user)}, sort_key="compatibility_score", reverse=True)
    return [JobMatchResponse(**match) for match in matches]


@router.post("/applications", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
async def create_application(payload: ApplicationCreate, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    if payload.status not in APPLICATION_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid application status")
    job = await db.find_one("job_listings", {"id": payload.job_id, "user_id": user_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    existing = await db.find_one("applications", {"user_id": user_id, "job_id": payload.job_id})
    if existing:
        raise HTTPException(status_code=409, detail="This job is already in your application tracker.")
    record = await db.insert_one("applications", {"user_id": user_id, **payload.model_dump()})
    await _create_reminder_notification(user_id, record, job)
    return ApplicationResponse(**record, job=_listing_response(job))


@router.get("/applications", response_model=List[ApplicationResponse])
async def list_applications(current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    applications = await db.find_many("applications", {"user_id": user_id}, sort_key="updated_at", reverse=True)
    result = []
    for application in applications:
        job = await db.find_one("job_listings", {"id": application["job_id"], "user_id": user_id})
        result.append(ApplicationResponse(**application, job=_listing_response(job) if job else None))
    return result


@router.patch("/applications/{application_id}", response_model=ApplicationResponse)
async def update_application(application_id: str, payload: ApplicationUpdate, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    application = await db.find_one("applications", {"id": application_id, "user_id": user_id})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    update = payload.model_dump(exclude_none=True)
    if update.get("status") and update["status"] not in APPLICATION_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid application status")
    if update.get("status") == "Applied" and not application.get("applied_date"):
        update["applied_date"] = datetime.utcnow().isoformat()
    await db.update_one("applications", {"id": application_id, "user_id": user_id}, update)
    application.update(update)
    job = await db.find_one("job_listings", {"id": application["job_id"], "user_id": user_id})
    if job and update.get("follow_up_date"):
        await _create_reminder_notification(user_id, application, job)
    return ApplicationResponse(**application, job=_listing_response(job) if job else None)


@router.get("/applications/stats/summary")
async def application_stats(current_user: dict = Depends(get_current_user)):
    applications = await db.find_many("applications", {"user_id": _user_id(current_user)}, limit=1000)
    by_status = {status_name: sum(1 for app in applications if app.get("status") == status_name) for status_name in APPLICATION_STATUSES}
    return {"total": len(applications), "by_status": by_status, "interviews": by_status["Interview"], "follow_ups": sum(1 for app in applications if app.get("follow_up_date"))}


@router.get("/analytics/dashboard")
async def dashboard_analytics(current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    applications = await db.find_many("applications", {"user_id": user_id}, limit=1000)
    matches = await db.find_many("job_matches", {"user_id": user_id}, sort_key="created_at", reverse=False, limit=1000)
    roadmaps = await db.find_many("roadmaps", {"user_id": user_id}, sort_key="created_at", reverse=True, limit=1)
    status_counts = {name: sum(1 for item in applications if item.get("status") == name) for name in APPLICATION_STATUSES}
    trend = [{"date": item.get("created_at", "")[:10], "score": item.get("compatibility_score", 0)} for item in matches]
    items = roadmaps[0].get("items", []) if roadmaps else []
    return {
        "status_counts": status_counts,
        "match_trend": trend,
        "skill_progress": {"total": len(items), "completed": sum(1 for item in items if item.get("completed"))},
        "selection_rate": round((status_counts["Selected"] / max(1, len(applications))) * 100),
    }


@router.post("/documents/generate", response_model=GeneratedDocumentResponse)
async def generate_application_document(payload: ApplicationDocumentRequest, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    job = await db.find_one("job_listings", {"id": payload.job_id, "user_id": user_id})
    resume = await db.find_one("resumes", {"user_id": user_id})
    if not job or not resume:
        raise HTTPException(status_code=400, detail="A saved job and analyzed resume are required.")
    content = career_service.truthful_document(resume, job, payload.document_type, payload.question or "")
    record = await db.insert_one("generated_documents", {"user_id": user_id, "job_id": payload.job_id, "document_type": payload.document_type, "content": content, "status": "Draft — review required"})
    return GeneratedDocumentResponse(**record)


@router.get("/documents/{document_id}/download")
async def download_generated_document(document_id: str, current_user: dict = Depends(get_current_user)):
    """Render a user-reviewed generated draft as a simple, printable PDF."""
    user_id = _user_id(current_user)
    document = await db.find_one("generated_documents", {"id": document_id, "user_id": user_id})
    if not document:
        raise HTTPException(status_code=404, detail="Generated document not found")
    if document.get("status") != "Reviewed":
        raise HTTPException(status_code=409, detail="Review and approve this draft before downloading it.")
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="PDF export is unavailable; install reportlab from requirements.txt.") from exc
    output_path = os.path.join(settings.GENERATED_DOCUMENT_DIR, f"{document_id}.pdf")
    pdf = canvas.Canvas(output_path, pagesize=LETTER)
    width, height = LETTER
    y = height - 54
    pdf.setTitle(f"CareerPath Draft - {document['document_type']}")
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(54, y, "CareerPath - Review Required Draft")
    y -= 28
    pdf.setFont("Helvetica", 10)
    for paragraph in document.get("content", "").splitlines() or [""]:
        lines = textwrap.wrap(paragraph, width=92) or [""]
        for line in lines:
            if y < 54:
                pdf.showPage(); pdf.setFont("Helvetica", 10); y = height - 54
            pdf.drawString(54, y, line)
            y -= 14
        y -= 5
    pdf.save()
    await db.update_one("generated_documents", {"id": document_id, "user_id": user_id}, {"file_path": output_path})
    return FileResponse(output_path, media_type="application/pdf", filename=f"careerpath-{document['document_type']}.pdf")


@router.patch("/documents/{document_id}/review", response_model=GeneratedDocumentResponse)
async def mark_generated_document_reviewed(document_id: str, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    document = await db.find_one("generated_documents", {"id": document_id, "user_id": user_id})
    if not document:
        raise HTTPException(status_code=404, detail="Generated document not found")
    await db.update_one("generated_documents", {"id": document_id, "user_id": user_id}, {"status": "Reviewed"})
    document["status"] = "Reviewed"
    return GeneratedDocumentResponse(**document)


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    profile = await db.find_one("user_profiles", {"user_id": user_id})
    if not profile:
        profile = await db.insert_one("user_profiles", {"user_id": user_id, "target_roles": [], "preferred_locations": [], "employment_types": []})
    return ProfileResponse(**profile)


@router.put("/profile", response_model=ProfileResponse)
async def update_profile(payload: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    profile = await db.find_one("user_profiles", {"user_id": user_id})
    if profile:
        await db.update_one("user_profiles", {"id": profile["id"], "user_id": user_id}, payload.model_dump())
        profile.update(payload.model_dump())
    else:
        profile = await db.insert_one("user_profiles", {"user_id": user_id, **payload.model_dump()})
    return ProfileResponse(**profile)


@router.get("/notifications", response_model=List[NotificationResponse])
async def list_notifications(current_user: dict = Depends(get_current_user)):
    notifications = await db.find_many("notifications", {"user_id": _user_id(current_user)}, sort_key="created_at", reverse=True)
    return [NotificationResponse(**item) for item in notifications]


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    notification = await db.find_one("notifications", {"id": notification_id, "user_id": user_id})
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    await db.update_one("notifications", {"id": notification_id, "user_id": user_id}, {"read": True})
    notification["read"] = True
    return NotificationResponse(**notification)


@router.post("/roadmap", response_model=RoadmapResponse)
async def create_roadmap(current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    matches = await db.find_many("job_matches", {"user_id": user_id}, sort_key="compatibility_score", reverse=True, limit=1)
    if not matches:
        raise HTTPException(status_code=400, detail="Create a job match before generating a roadmap.")
    match = matches[0]
    job = await db.find_one("job_listings", {"id": match["job_id"], "user_id": user_id})
    items = [{"week": index + 1, "skill": skill, "target": f"Build or document verified evidence of {skill}.", "completed": False} for index, skill in enumerate(match.get("missing_skills", [])[:6])]
    record = await db.insert_one("roadmaps", {"user_id": user_id, "target_role": job.get("title", "Target role"), "items": items})
    return RoadmapResponse(**record)


@router.post("/agent/run", response_model=CareerAgentResponse)
async def run_career_agent(payload: CareerAgentRequest, current_user: dict = Depends(get_current_user)):
    """Safe, auditable planning agent. It never sends applications or shares profile data."""
    user_id = _user_id(current_user)
    jobs = await db.find_many("job_listings", {"user_id": user_id}, limit=50)
    plan = ["Read saved resume profile", "Review saved job listings", "Rank job matches", "Prepare drafts only after review"]
    results: List[Dict[str, Any]] = []
    resume = await db.find_one("resumes", {"user_id": user_id})
    if resume:
        for job in jobs:
            results.append({"job_id": job["id"], "title": job["title"], **career_service.match_job(resume, job)})
        results.sort(key=lambda item: item["compatibility_score"], reverse=True)
    requires_approval = bool(results) and not payload.approve_saves
    task = await db.insert_one("agent_tasks", {"user_id": user_id, "instruction": payload.instruction, "plan": plan, "results": results[:10], "status": "Awaiting approval" if requires_approval else "Completed", "requires_approval": requires_approval})
    return CareerAgentResponse(id=task["id"], status=task["status"], plan=plan, results=results[:10], requires_approval=requires_approval)


@router.post("/mock-interviews", response_model=MockInterviewStartResponse, status_code=status.HTTP_201_CREATED)
async def start_mock_interview(payload: MockInterviewStartRequest, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    resume = await db.find_one("resumes", {"user_id": user_id})
    if not resume:
        raise HTTPException(status_code=400, detail="Analyze a resume before starting a mock interview.")
    job = await db.find_one("job_listings", {"id": payload.job_id, "user_id": user_id}) if payload.job_id else None
    role = payload.role or (job.get("title") if job else "your target role")
    skills = (job or {}).get("required_skills") or resume.get("skills", [])[:3]
    projects = [project.get("name", "a resume project") for project in resume.get("projects", []) if isinstance(project, dict)]
    questions = [
        f"Tell me about yourself and why you are interested in the {role} role.",
        f"Describe a verified project from your resume, such as {projects[0] if projects else 'your most relevant project'}, and your contribution.",
        f"How have you used {skills[0] if skills else 'your strongest technical skill'} in practice?",
        f"How would you approach a challenge relevant to {role}? Explain your reasoning and trade-offs.",
    ]
    session = await db.insert_one("interview_sessions", {"user_id": user_id, "job_id": payload.job_id, "role": role, "questions": questions, "answers": []})
    return MockInterviewStartResponse(id=session["id"], role=role, questions=questions, created_at=session["created_at"])


@router.post("/mock-interviews/{session_id}/answers", response_model=MockInterviewFeedbackResponse)
async def evaluate_mock_answer(session_id: str, payload: MockInterviewAnswerRequest, current_user: dict = Depends(get_current_user)):
    user_id = _user_id(current_user)
    session = await db.find_one("interview_sessions", {"id": session_id, "user_id": user_id})
    if not session or payload.question_index >= len(session.get("questions", [])):
        raise HTTPException(status_code=404, detail="Interview question not found")
    resume = await db.find_one("resumes", {"user_id": user_id}) or {}
    job = await db.find_one("job_listings", {"id": session.get("job_id"), "user_id": user_id}) if session.get("job_id") else {}
    evidence_terms = set(skill.lower() for skill in resume.get("skills", []) + resume.get("technologies", []) + job.get("required_skills", []))
    answer_terms = set(payload.answer.lower().split())
    relevance = min(100, round((len(evidence_terms & answer_terms) / max(1, min(len(evidence_terms), 5))) * 100))
    completeness = min(100, 35 + min(65, len(payload.answer.split()) * 2))
    clarity = 80 if any(marker in payload.answer.lower() for marker in ["because", "result", "impact", "example"]) else 55
    overall = round((relevance * 0.45) + (completeness * 0.30) + (clarity * 0.25))
    feedback = []
    if relevance < 60: feedback.append("Connect your answer to a verified skill, project, or experience from your resume.")
    if completeness < 70: feedback.append("Add context, your concrete action, and a measurable or observable result using the STAR structure.")
    if clarity < 70: feedback.append("State the reasoning and outcome explicitly; use a concise example rather than broad claims.")
    if not feedback: feedback.append("Strong answer structure. Keep claims tied to verifiable resume evidence.")
    answers = session.get("answers", []) + [{"question_index": payload.question_index, "answer": payload.answer, "overall_score": overall, "created_at": datetime.utcnow().isoformat()}]
    await db.update_one("interview_sessions", {"id": session_id, "user_id": user_id}, {"answers": answers})
    return MockInterviewFeedbackResponse(relevance_score=relevance, completeness_score=completeness, clarity_score=clarity, overall_score=overall, feedback=feedback)

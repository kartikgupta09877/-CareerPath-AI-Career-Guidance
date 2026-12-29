from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.models.schemas import InterviewPrepRequest, InterviewPrepResponse
from app.services.interview_service import interview_service

router = APIRouter(prefix="/api/interview", tags=["Interview Prep"])

@router.post("/generate", response_model=InterviewPrepResponse)
async def generate_interview_prep(payload: InterviewPrepRequest, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    res = interview_service.generate_interview_prep(
        user_id=user_id,
        job_text=payload.job_description or "",
        focus_areas=payload.focus_areas or []
    )
    return InterviewPrepResponse(**res)

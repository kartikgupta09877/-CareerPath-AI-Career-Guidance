from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.models.schemas import CareerRecommendationResponse
from app.core.database import db
from app.services.recommendation_service import recommendation_service

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])

@router.get("", response_model=CareerRecommendationResponse)
async def get_career_recommendations(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    resume = await db.find_one("resumes", {"user_id": user_id})
    res = recommendation_service.generate_recommendations(user_id=user_id, resume_data=resume)
    return CareerRecommendationResponse(**res)

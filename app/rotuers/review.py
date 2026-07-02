# app/routers/review.py

from fastapi import APIRouter
from app.schemas.review import ReviewStartRequest, ReviewStartResponse
from app.services.review_orchestrator import start_review

router = APIRouter(prefix="/api/v1", tags=["review"])


@router.post("/review/start", response_model=ReviewStartResponse)
async def review_start(request: ReviewStartRequest):
    return await start_review(request)
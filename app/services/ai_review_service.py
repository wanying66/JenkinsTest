# app/services/ai_review_service.py

from app.schemas.review import ReviewStartRequest
from app.clients.ai_client import AIClient


async def run_ai_review(request: ReviewStartRequest, mr):
    ai_client = AIClient()
    pass
# app/services/mr_service.py

from app.schemas.review import ReviewStartRequest
from app.clients.gitlab_client import GitLabClient


async def create_or_find_mr(request: ReviewStartRequest):
    gitlab_client = GitLabClient()
    pass
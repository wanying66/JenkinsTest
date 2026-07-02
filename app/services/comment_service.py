# app/services/comment_service.py

from app.schemas.review import ReviewStartRequest
from app.clients.gitlab_client import GitLabClient


async def post_review_comment(request: ReviewStartRequest, mr, review):
    gitlab_client = GitLabClient()
    pass
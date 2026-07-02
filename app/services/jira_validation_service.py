# app/services/jira_validation_service.py

from app.schemas.review import ReviewStartRequest
from app.clients.jira_client import JiraClient


async def validate_jira(request: ReviewStartRequest):
    jira_client = JiraClient()
    pass
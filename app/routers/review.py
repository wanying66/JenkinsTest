from fastapi import APIRouter, Header, HTTPException

from app.config import get_settings
from app.schemas.review import ReviewStartRequest, ReviewStartResponse
from app.services.review_orchestrator import start_review

router = APIRouter(prefix="/api/v1", tags=["review"])


@router.post("/webhook/gitlab", response_model=ReviewStartResponse)
async def gitlab_webhook(
    request: ReviewStartRequest,
    x_gitlab_token: str | None = Header(default=None),
    x_gitlab_event: str | None = Header(default=None),
) -> ReviewStartResponse:
    """Entry point for the GitLab push-event webhook.

    If GITLAB_WEBHOOK_SECRET is configured, the X-Gitlab-Token header sent by
    GitLab must match it, so arbitrary callers cannot trigger reviews.
    """
    secret = get_settings().gitlab_webhook_secret
    if secret and x_gitlab_token != secret:
        raise HTTPException(status_code=401, detail="invalid webhook token")

    if x_gitlab_event and x_gitlab_event != "Push Hook":
        return ReviewStartResponse(
            status="skipped",
            failed_step="commit_validation",
            reason=f"ignoring event '{x_gitlab_event}', only push events are handled",
        )

    return await start_review(request)


@router.post("/review/start", response_model=ReviewStartResponse)
async def review_start(request: ReviewStartRequest) -> ReviewStartResponse:
    """Compatibility entry point used by the Jenkins pipeline."""
    return await start_review(request)

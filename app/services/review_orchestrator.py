# app/services/review_orchestrator.py

from app.errors import WorkflowStepError
from app.schemas.review import ReviewStartRequest, ReviewStartResponse

from app.services.commit_validation_service import validate_commit
from app.services.jira_validation_service import validate_jira
from app.services.mr_service import create_or_find_mr
from app.services.ai_review_service import run_ai_review
from app.services.comment_service import post_review_comment


async def start_review(request: ReviewStartRequest) -> ReviewStartResponse:
    try:
        await validate_commit(request)
        await validate_jira(request)

        mr = await create_or_find_mr(request)
        review = await run_ai_review(request, mr)

        await post_review_comment(request, mr, review)

        return ReviewStartResponse(
            status="success",
            failed_step=None,
            reason=None,
            mr_iid=getattr(mr, "iid", None),
        )

    except WorkflowStepError as exc:
        return ReviewStartResponse(
            status="failed",
            failed_step=exc.step,
            reason=exc.reason,
        )
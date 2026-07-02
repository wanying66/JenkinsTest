"""Step 7: append the review result to the merge request as a note."""

from __future__ import annotations

from app.clients.gitlab_client import GitLabClient
from app.errors import ExternalServiceError, WorkflowStepError
from app.schemas.review import GitLabMergeRequest, ReviewResult, WorkflowContext

STEP = "post_comment"


async def post_review_comment(
    context: WorkflowContext, mr: GitLabMergeRequest, review: ReviewResult
) -> None:
    model_suffix = f" (model: {review.model})" if review.model else ""
    body = (
        f"## Automated Code Review{model_suffix}\n\n"
        f"**Jira issue:** {context.jira_issue_key} | "
        f"**Commit:** {context.after_sha}\n\n"
        f"{review.text}"
    )

    try:
        gitlab_client = GitLabClient()
        await gitlab_client.post_merge_request_comment(
            context.project_id, mr.iid, body
        )
    except ExternalServiceError as exc:
        raise WorkflowStepError(STEP, exc.reason)

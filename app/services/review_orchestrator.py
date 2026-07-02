"""Runs the review workflow triggered by a GitLab push event.

Steps:
1-3. validate_commit  - normalize push data, extract the Jira issue key
4.   validate_jira    - fetch the issue and validate state/project/repo/branch
5.   create_or_find_mr - reuse or create the merge request for the branch
6.   run_ai_review    - send the MR diff to the LLM
7.   post_review_comment - append the review to the MR
8.   notify_issue_owner - optional, best-effort email to the issue owner
"""

from __future__ import annotations

from app.errors import WorkflowStepError
from app.schemas.review import ReviewStartRequest, ReviewStartResponse

from app.services.commit_validation_service import validate_commit
from app.services.jira_validation_service import validate_jira
from app.services.mr_service import create_or_find_mr
from app.services.ai_review_service import run_ai_review
from app.services.comment_service import post_review_comment
from app.services.notification_service import notify_issue_owner


async def start_review(request: ReviewStartRequest) -> ReviewStartResponse:
    context = None
    try:
        context = await validate_commit(request)
        issue = await validate_jira(context)

        mr = await create_or_find_mr(context)
        review = await run_ai_review(context, mr)

        await post_review_comment(context, mr, review)
        await notify_issue_owner(context, mr, review, issue)

        return ReviewStartResponse(
            status="success",
            failed_step=None,
            reason=None,
            mr_iid=mr.iid,
            issue_key=context.jira_issue_key,
        )

    except WorkflowStepError as exc:
        return ReviewStartResponse(
            status="failed",
            failed_step=exc.step,
            reason=exc.reason,
            issue_key=context.jira_issue_key if context else None,
        )

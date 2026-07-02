"""Step 5: reuse the open MR for the branch, or create one if missing."""

from __future__ import annotations

from app.clients.gitlab_client import GitLabClient
from app.config import get_settings
from app.errors import ExternalServiceError, WorkflowStepError
from app.schemas.review import GitLabMergeRequest, WorkflowContext

STEP = "mr_creation"


async def create_or_find_mr(context: WorkflowContext) -> GitLabMergeRequest:
    settings = get_settings()
    target_branch = context.target_branch or settings.default_target_branch

    try:
        gitlab_client = GitLabClient()
        existing = await gitlab_client.list_open_merge_requests(
            context.project_id, context.source_branch
        )
    except ExternalServiceError as exc:
        raise WorkflowStepError(STEP, exc.reason)

    for mr in existing:
        if mr.get("target_branch") == target_branch:
            return GitLabMergeRequest(**mr)

    if context.source_branch == target_branch:
        raise WorkflowStepError(
            STEP,
            f"push is on target branch '{target_branch}'; nothing to merge",
        )

    # Prefix the title with the issue key so GitLab/Jira integrations link
    # the MR back to the issue automatically.
    first_line = context.commit_message.splitlines()[0][:200]
    title = first_line
    if not title.startswith(context.jira_issue_key):
        title = f"{context.jira_issue_key}: {title}"

    description = (
        f"Automated merge request for `{context.source_branch}`.\n\n"
        f"- Jira issue: {context.jira_issue_key}\n"
        f"- Head commit: {context.after_sha}\n"
    )

    try:
        created = await gitlab_client.create_merge_request(
            project_id=context.project_id,
            source_branch=context.source_branch,
            target_branch=target_branch,
            title=title,
            description=description,
        )
    except ExternalServiceError as exc:
        raise WorkflowStepError(STEP, exc.reason)

    return GitLabMergeRequest(**created)

"""Step 6: build the MR diff and send it to the LLM for review."""

from __future__ import annotations

from app.clients.ai_client import AIClient
from app.clients.gitlab_client import GitLabClient
from app.errors import ExternalServiceError, WorkflowStepError
from app.schemas.review import GitLabMergeRequest, ReviewResult, WorkflowContext

STEP = "ai_review"


def _build_diff(changes: dict) -> str:
    """Convert the GitLab MR /changes payload into a unified-diff string."""
    parts: list[str] = []
    for change in changes.get("changes", []):
        old_path = change.get("old_path", "")
        new_path = change.get("new_path", "")
        parts.append(f"--- a/{old_path}\n+++ b/{new_path}\n{change.get('diff', '')}")
    return "\n".join(parts)


async def run_ai_review(
    context: WorkflowContext, mr: GitLabMergeRequest
) -> ReviewResult:
    try:
        gitlab_client = GitLabClient()
        changes = await gitlab_client.get_merge_request_changes(
            context.project_id, mr.iid
        )
    except ExternalServiceError as exc:
        raise WorkflowStepError(STEP, exc.reason)

    diff = _build_diff(changes)
    if not diff.strip():
        raise WorkflowStepError(STEP, f"merge request !{mr.iid} has no diff to review")

    context_summary = (
        f"Project: {context.project_path}\n"
        f"Branch: {context.source_branch}\n"
        f"Jira issue: {context.jira_issue_key}\n"
        f"Commit message: {context.commit_message.splitlines()[0]}"
    )

    try:
        ai_client = AIClient()
        response = await ai_client.review_diff(diff, context_summary)
        text = AIClient.extract_review_text(response)
    except ExternalServiceError as exc:
        raise WorkflowStepError(STEP, exc.reason)

    return ReviewResult(text=text, model=response.get("model"), raw=None)

"""Step 1-3: normalize the push event and extract the Jira issue key.

Supports both the native GitLab push webhook payload and the legacy
Jenkins-style flat payload so existing pipelines keep working.
"""

from __future__ import annotations

import re

from app.errors import WorkflowStepError
from app.schemas.review import ReviewStartRequest, WorkflowContext

STEP = "commit_validation"

# Standard Jira key format: uppercase project key, dash, number (e.g. OPM-123).
JIRA_KEY_PATTERN = re.compile(r"\b([A-Z][A-Z0-9]+-\d+)\b")

EMPTY_SHA = "0" * 40


def extract_jira_key(commit_message: str) -> str | None:
    match = JIRA_KEY_PATTERN.search(commit_message or "")
    return match.group(1) if match else None


def _branch_from_ref(ref: str | None) -> str | None:
    if not ref:
        return None
    prefix = "refs/heads/"
    return ref[len(prefix):] if ref.startswith(prefix) else ref


async def validate_commit(request: ReviewStartRequest) -> WorkflowContext:
    if request.object_kind and request.object_kind != "push":
        raise WorkflowStepError(
            STEP, f"unsupported event type '{request.object_kind}', expected 'push'"
        )

    # Resolve project identity from either payload style.
    project = request.project
    project_id = project.id if project else None
    project_path = (project.path_with_namespace if project else None) or (
        f"{request.gitlabSourceNamespace}/{request.gitlabSourceRepoName}"
        if request.gitlabSourceNamespace and request.gitlabSourceRepoName
        else None
    )
    project_name = (project.name if project else None) or request.gitlabSourceRepoName

    if project_id is None:
        raise WorkflowStepError(STEP, "missing project id in webhook payload")
    if not project_path:
        raise WorkflowStepError(STEP, "missing project path in webhook payload")

    source_branch = _branch_from_ref(request.ref) or request.gitlabBranch
    if not source_branch:
        raise WorkflowStepError(STEP, "missing branch in webhook payload")

    after_sha = request.after or request.checkout_sha or request.gitlabAfter
    if not after_sha or after_sha == EMPTY_SHA:
        # An all-zero 'after' SHA means the branch was deleted; nothing to review.
        raise WorkflowStepError(STEP, "push has no head commit (branch deleted?)")

    # Use the head commit of the push. GitLab orders `commits` oldest-first,
    # so the last entry matches the `after` SHA.
    head_commit = None
    for commit in request.commits:
        if commit.id == after_sha:
            head_commit = commit
            break
    if head_commit is None and request.commits:
        head_commit = request.commits[-1]

    commit_message = (head_commit.message if head_commit else "") or ""
    if not commit_message:
        raise WorkflowStepError(STEP, "missing commit message in webhook payload")

    jira_key = extract_jira_key(commit_message)
    if not jira_key:
        raise WorkflowStepError(
            STEP, f"no Jira issue key found in commit message: {commit_message[:120]!r}"
        )

    # Collect the union of files touched by all commits in the push.
    changed_files: list[str] = []
    seen: set[str] = set()
    for commit in request.commits:
        for path in [*commit.added, *commit.modified, *commit.removed]:
            if path not in seen:
                seen.add(path)
                changed_files.append(path)

    return WorkflowContext(
        project_id=project_id,
        project_path=project_path,
        project_name=project_name or project_path.split("/")[-1],
        source_branch=source_branch,
        target_branch=request.gitlabTargetBranch or "",
        after_sha=after_sha,
        before_sha=request.before,
        commit_message=commit_message,
        jira_issue_key=jira_key,
        changed_files=changed_files,
    )

"""Step 4: fetch the Jira issue and validate it against the push data.

Validation rules:
- The issue must exist and be in one of the allowed statuses
  (default: Assigned or Resolved).
- If the issue carries project/repo/branch metadata (via configurable custom
  fields), each present value must match the push. Fields that are not
  configured or empty on the issue are skipped rather than failed, because
  not every Jira setup tracks repo/branch on the issue.
"""

from __future__ import annotations

from typing import Any

from app.clients.jira_client import JiraClient
from app.config import get_settings
from app.errors import ExternalServiceError, WorkflowStepError
from app.schemas.review import WorkflowContext

STEP = "jira_validation"


def _field_value(fields: dict, field_id: str | None) -> str | None:
    """Read a custom field that may be a string, option object, or list."""
    if not field_id:
        return None
    value: Any = fields.get(field_id)
    if value is None:
        return None
    if isinstance(value, dict):
        value = value.get("value") or value.get("name")
    if isinstance(value, list):
        value = value[0] if value else None
        if isinstance(value, dict):
            value = value.get("value") or value.get("name")
    return str(value).strip() if value is not None else None


def _check_match(kind: str, expected: str | None, actual: str) -> None:
    if expected and expected.lower() != actual.lower():
        raise WorkflowStepError(
            STEP, f"issue {kind} '{expected}' does not match push {kind} '{actual}'"
        )


async def validate_jira(context: WorkflowContext) -> dict:
    settings = get_settings()

    try:
        jira_client = JiraClient()
        issue = await jira_client.get_issue(context.jira_issue_key)
    except ExternalServiceError as exc:
        raise WorkflowStepError(STEP, exc.reason)

    fields = issue.get("fields", {})

    status = (fields.get("status") or {}).get("name", "")
    allowed = settings.jira_allowed_statuses
    if status.lower() not in {s.lower() for s in allowed}:
        raise WorkflowStepError(
            STEP,
            f"issue {context.jira_issue_key} status is '{status}', "
            f"expected one of: {', '.join(allowed)}",
        )

    # Project: compare the Jira project key against the key embedded in the
    # issue key (always consistent) and, if configured, a custom field that
    # names the GitLab project.
    issue_project_key = (fields.get("project") or {}).get("key", "")
    expected_project_key = context.jira_issue_key.split("-")[0]
    if issue_project_key and issue_project_key != expected_project_key:
        raise WorkflowStepError(
            STEP,
            f"issue belongs to Jira project '{issue_project_key}', "
            f"expected '{expected_project_key}'",
        )

    project_field = _field_value(fields, settings.jira_project_field)
    if project_field:
        if project_field.lower() not in {
            context.project_path.lower(),
            context.project_name.lower(),
        }:
            raise WorkflowStepError(
                STEP,
                f"issue project '{project_field}' does not match "
                f"push project '{context.project_path}'",
            )

    repo_field = _field_value(fields, settings.jira_repo_field)
    if repo_field:
        if repo_field.lower() not in {
            context.project_path.lower(),
            context.project_name.lower(),
        }:
            raise WorkflowStepError(
                STEP,
                f"issue repo '{repo_field}' does not match "
                f"push repo '{context.project_path}'",
            )

    _check_match(
        "branch",
        _field_value(fields, settings.jira_branch_field),
        context.source_branch,
    )

    return issue

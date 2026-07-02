"""Step 8 (optional): email the review summary to the Jira issue owner.

This step is best-effort: it only runs when SEND_ISSUE_OWNER_EMAIL is
enabled and SMTP is configured, and failures are logged but never fail the
review workflow, since the review itself has already been posted to the MR.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

import anyio

from app.config import get_settings
from app.schemas.review import GitLabMergeRequest, ReviewResult, WorkflowContext

logger = logging.getLogger(__name__)


def _issue_owner_email(issue: dict) -> str | None:
    fields = issue.get("fields", {})
    # Prefer the assignee (the person working the issue); fall back to reporter.
    for role in ("assignee", "reporter"):
        person = fields.get(role) or {}
        email = person.get("emailAddress")
        if email:
            return email
    return None


def _send_email(host: str, port: int, use_tls: bool, username: str | None,
                password: str | None, message: EmailMessage) -> None:
    with smtplib.SMTP(host, port, timeout=20) as smtp:
        if use_tls:
            smtp.starttls()
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)


async def notify_issue_owner(
    context: WorkflowContext,
    mr: GitLabMergeRequest,
    review: ReviewResult,
    issue: dict,
) -> None:
    settings = get_settings()
    if not settings.send_issue_owner_email:
        return
    if not (settings.smtp_host and settings.smtp_sender):
        logger.warning(
            "SEND_ISSUE_OWNER_EMAIL is enabled but SMTP_HOST/SMTP_SENDER "
            "are not configured; skipping email"
        )
        return

    recipient = _issue_owner_email(issue)
    if not recipient:
        logger.info(
            "no owner email found on issue %s; skipping email",
            context.jira_issue_key,
        )
        return

    message = EmailMessage()
    message["From"] = settings.smtp_sender
    message["To"] = recipient
    message["Subject"] = (
        f"[Code Review] {context.jira_issue_key} - {context.project_name} "
        f"({context.source_branch})"
    )
    mr_link = mr.web_url or f"!{mr.iid}"
    message.set_content(
        f"An automated code review was posted on merge request {mr_link}.\n\n"
        f"Jira issue: {context.jira_issue_key}\n"
        f"Commit: {context.after_sha}\n\n"
        f"{review.text}\n"
    )

    try:
        await anyio.to_thread.run_sync(
            lambda: _send_email(
                settings.smtp_host,
                settings.smtp_port,
                settings.smtp_use_tls,
                settings.smtp_username,
                settings.smtp_password,
                message,
            )
        )
    except Exception:
        logger.exception("failed to send review email to %s", recipient)

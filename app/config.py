"""Application configuration helpers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_csv(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    gitlab_base_url: str
    gitlab_api_base_url: str
    gitlab_token: str | None
    gitlab_webhook_secret: str | None
    gitlab_timeout_seconds: int
    default_target_branch: str

    jira_base_url: str | None
    jira_user_email: str | None
    jira_api_token: str | None
    jira_project_field: str | None
    jira_repo_field: str | None
    jira_branch_field: str | None
    jira_allowed_statuses: list[str]

    llm_api_url: str | None
    llm_api_key: str | None
    llm_model: str
    llm_timeout_seconds: int

    send_issue_owner_email: bool
    smtp_host: str | None
    smtp_port: int
    smtp_username: str | None
    smtp_password: str | None
    smtp_sender: str | None
    smtp_use_tls: bool


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    gitlab_base_url = os.getenv("GITLAB_BASE_URL", "https://gitlab.com").rstrip("/")
    gitlab_api_base_url = (
        os.getenv("GITLAB_API_BASE_URL", f"{gitlab_base_url}/api/v4").rstrip("/")
    )
    jira_base_url = os.getenv("JIRA_BASE_URL")
    if jira_base_url:
        jira_base_url = jira_base_url.rstrip("/")

    return Settings(
        gitlab_base_url=gitlab_base_url,
        gitlab_api_base_url=gitlab_api_base_url,
        gitlab_token=os.getenv("GITLAB_TOKEN"),
        gitlab_webhook_secret=os.getenv("GITLAB_WEBHOOK_SECRET"),
        gitlab_timeout_seconds=int(os.getenv("GITLAB_TIMEOUT_SECONDS", "20")),
        default_target_branch=os.getenv("DEFAULT_TARGET_BRANCH", "main"),
        jira_base_url=jira_base_url,
        jira_user_email=os.getenv("JIRA_USER_EMAIL"),
        jira_api_token=os.getenv("JIRA_API_TOKEN"),
        jira_project_field=os.getenv("JIRA_PROJECT_FIELD"),
        jira_repo_field=os.getenv("JIRA_REPO_FIELD"),
        jira_branch_field=os.getenv("JIRA_BRANCH_FIELD"),
        jira_allowed_statuses=_env_csv(
            "JIRA_ALLOWED_STATUSES", ["Assigned", "Resolved"]
        ),
        llm_api_url=os.getenv("LLM_API_URL"),
        llm_api_key=os.getenv("LLM_API_KEY"),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
        send_issue_owner_email=_env_bool("SEND_ISSUE_OWNER_EMAIL", False),
        smtp_host=os.getenv("SMTP_HOST"),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=os.getenv("SMTP_USERNAME"),
        smtp_password=os.getenv("SMTP_PASSWORD"),
        smtp_sender=os.getenv("SMTP_SENDER"),
        smtp_use_tls=_env_bool("SMTP_USE_TLS", True),
    )


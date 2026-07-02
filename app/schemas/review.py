"""Pydantic schemas for the review endpoint and workflow."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class GitLabProjectInfo(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    namespace: Optional[str] = None
    path_with_namespace: Optional[str] = None
    web_url: Optional[str] = None


class GitLabPushCommit(BaseModel):
    id: Optional[str] = None
    message: Optional[str] = None
    timestamp: Optional[str] = None
    url: Optional[str] = None
    added: list[str] = Field(default_factory=list)
    modified: list[str] = Field(default_factory=list)
    removed: list[str] = Field(default_factory=list)


class WorkflowContext(BaseModel):
    project_id: int
    project_path: str
    project_name: str
    source_branch: str
    target_branch: str
    after_sha: str
    before_sha: Optional[str] = None
    commit_message: str
    jira_issue_key: str
    changed_files: list[str] = Field(default_factory=list)


class GitLabMergeRequest(BaseModel):
    iid: int
    title: str
    web_url: Optional[str] = None
    source_branch: Optional[str] = None
    target_branch: Optional[str] = None


class ReviewResult(BaseModel):
    text: str
    model: Optional[str] = None
    raw: Optional[Any] = None


class ReviewStartRequest(BaseModel):
    # Native GitLab push payload fields
    object_kind: Optional[str] = None
    ref: Optional[str] = None
    before: Optional[str] = None
    after: Optional[str] = None
    checkout_sha: Optional[str] = None
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    project: Optional[GitLabProjectInfo] = None
    commits: list[GitLabPushCommit] = Field(default_factory=list)

    # Legacy/Jenkins fields kept for compatibility
    gitlabSourceNamespace: Optional[str] = None
    gitlabSourceRepoName: Optional[str] = None
    gitlabSourceRepoHttpUrl: Optional[str] = None
    gitlabBranch: Optional[str] = None
    gitlabAfter: Optional[str] = None
    gitlabTargetBranch: Optional[str] = None
    gitlabUserEmail: Optional[str] = None


class ReviewStartResponse(BaseModel):
    status: str
    failed_step: Optional[str] = None
    reason: Optional[str] = None
    mr_iid: Optional[int] = None
    issue_key: Optional[str] = None
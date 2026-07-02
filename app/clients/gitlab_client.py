"""Thin wrapper around the GitLab REST API (v4)."""

from __future__ import annotations

from typing import Any

import anyio
import requests

from app.config import get_settings
from app.errors import ExternalServiceError


class GitLabClient:
    def __init__(self):
        settings = get_settings()
        if not settings.gitlab_token:
            raise ExternalServiceError("gitlab", "GITLAB_TOKEN is not configured")
        self._base_url = settings.gitlab_api_base_url
        self._timeout = settings.gitlab_timeout_seconds
        self._headers = {"PRIVATE-TOKEN": settings.gitlab_token}

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self._base_url}{path}"
        try:
            response = requests.request(
                method,
                url,
                headers=self._headers,
                timeout=self._timeout,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise ExternalServiceError("gitlab", f"request to {path} failed: {exc}")

        if response.status_code >= 400:
            raise ExternalServiceError(
                "gitlab",
                f"{method} {path} returned {response.status_code}: {response.text[:500]}",
            )
        return response.json()

    async def _arequest(self, method: str, path: str, **kwargs: Any) -> Any:
        # requests is blocking; run it in a worker thread so the FastAPI
        # event loop is not blocked while waiting on GitLab.
        return await anyio.to_thread.run_sync(
            lambda: self._request(method, path, **kwargs)
        )

    async def get_commit(self, project_id: int, commit_sha: str) -> dict:
        return await self._arequest(
            "GET", f"/projects/{project_id}/repository/commits/{commit_sha}"
        )

    async def list_open_merge_requests(
        self, project_id: int, source_branch: str
    ) -> list[dict]:
        return await self._arequest(
            "GET",
            f"/projects/{project_id}/merge_requests",
            params={"state": "opened", "source_branch": source_branch},
        )

    async def create_merge_request(
        self,
        project_id: int,
        source_branch: str,
        target_branch: str,
        title: str,
        description: str = "",
    ) -> dict:
        return await self._arequest(
            "POST",
            f"/projects/{project_id}/merge_requests",
            json={
                "source_branch": source_branch,
                "target_branch": target_branch,
                "title": title,
                "description": description,
                "remove_source_branch": False,
            },
        )

    async def get_merge_request_changes(self, project_id: int, mr_iid: int) -> dict:
        return await self._arequest(
            "GET", f"/projects/{project_id}/merge_requests/{mr_iid}/changes"
        )

    async def post_merge_request_comment(
        self, project_id: int, mr_iid: int, body: str
    ) -> dict:
        return await self._arequest(
            "POST",
            f"/projects/{project_id}/merge_requests/{mr_iid}/notes",
            json={"body": body},
        )

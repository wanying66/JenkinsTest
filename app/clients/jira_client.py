"""Thin wrapper around the Jira Cloud REST API (v2)."""

from __future__ import annotations

from typing import Any

import anyio
import requests

from app.config import get_settings
from app.errors import ExternalServiceError


class JiraClient:
    def __init__(self):
        settings = get_settings()
        if not (
            settings.jira_base_url
            and settings.jira_user_email
            and settings.jira_api_token
        ):
            raise ExternalServiceError(
                "jira",
                "JIRA_BASE_URL, JIRA_USER_EMAIL and JIRA_API_TOKEN must be configured",
            )
        self._base_url = settings.jira_base_url
        self._auth = (settings.jira_user_email, settings.jira_api_token)

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self._base_url}/rest/api/2{path}"
        try:
            response = requests.request(
                method, url, auth=self._auth, timeout=20, **kwargs
            )
        except requests.RequestException as exc:
            raise ExternalServiceError("jira", f"request to {path} failed: {exc}")

        if response.status_code >= 400:
            raise ExternalServiceError(
                "jira",
                f"{method} {path} returned {response.status_code}: {response.text[:500]}",
            )
        return response.json()

    async def _arequest(self, method: str, path: str, **kwargs: Any) -> Any:
        return await anyio.to_thread.run_sync(
            lambda: self._request(method, path, **kwargs)
        )

    async def get_issue(self, issue_key: str) -> dict:
        return await self._arequest("GET", f"/issue/{issue_key}")

    async def get_myself(self) -> dict:
        return await self._arequest("GET", "/myself")

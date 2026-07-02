"""Client for an OpenAI-compatible chat-completions LLM API."""

from __future__ import annotations

from typing import Any

import anyio
import requests

from app.config import get_settings
from app.errors import ExternalServiceError

# Diffs larger than this are truncated before being sent to the LLM to stay
# within typical context-window and request-size limits.
MAX_DIFF_CHARS = 60_000

SYSTEM_PROMPT = (
    "You are a senior software engineer performing a code review on a GitLab "
    "merge request. Review the provided diff and report:\n"
    "1. Bugs or logical errors\n"
    "2. Security issues\n"
    "3. Performance concerns\n"
    "4. Readability / maintainability suggestions\n"
    "Be concise and concrete. Reference file names and line context from the "
    "diff. If the change looks good, say so explicitly."
)


class AIClient:
    def __init__(self):
        settings = get_settings()
        if not settings.llm_api_url:
            raise ExternalServiceError("llm", "LLM_API_URL is not configured")
        self._api_url = settings.llm_api_url
        self._api_key = settings.llm_api_key
        self._model = settings.llm_model
        self._timeout = settings.llm_timeout_seconds

    def _request(self, payload: dict) -> Any:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        try:
            response = requests.post(
                self._api_url, json=payload, headers=headers, timeout=self._timeout
            )
        except requests.RequestException as exc:
            raise ExternalServiceError("llm", f"request failed: {exc}")

        if response.status_code >= 400:
            raise ExternalServiceError(
                "llm",
                f"API returned {response.status_code}: {response.text[:500]}",
            )
        return response.json()

    async def review_diff(self, diff: str, context_summary: str = "") -> dict:
        if len(diff) > MAX_DIFF_CHARS:
            diff = diff[:MAX_DIFF_CHARS] + "\n\n[diff truncated for review]"

        user_content = "Review the following merge request diff."
        if context_summary:
            user_content += f"\n\nContext:\n{context_summary}"
        user_content += f"\n\n```diff\n{diff}\n```"

        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.2,
        }
        return await anyio.to_thread.run_sync(lambda: self._request(payload))

    @staticmethod
    def extract_review_text(response: dict) -> str:
        # OpenAI-compatible shape: choices[0].message.content
        try:
            return response["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError, AttributeError):
            raise ExternalServiceError(
                "llm", f"unexpected response shape: {str(response)[:300]}"
            )

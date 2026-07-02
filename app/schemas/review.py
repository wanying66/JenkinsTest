# app/schemas/review.py

from typing import Optional
from pydantic import BaseModel


class ReviewStartRequest(BaseModel):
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
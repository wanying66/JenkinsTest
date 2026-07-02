# app/clients/gitlab_client.py

class GitLabClient:
    def __init__(self):
        pass

    async def get_commit(self, project_id: str, commit_sha: str):
        pass

    async def get_merge_request(self, project_id: str, mr_iid: int):
        pass

    async def create_merge_request(self):
        pass

    async def get_merge_request_diff(self):
        pass

    async def post_merge_request_comment(self):
        pass


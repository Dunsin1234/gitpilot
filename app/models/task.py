from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    issue: str = Field(
        min_length=10,
        max_length=10000
    )

    repository_url: str | None = Field(
        default=None,
        max_length=500
    )


class GitHubIssueRequest(BaseModel):
    issue_url: str = Field(
        min_length=10,
        max_length=500
    )


class TaskResponse(BaseModel):
    status: str
    issue: str
    analysis: str
    plan: str
    execution_time: float

    repository_url: str | None = None
    commit: str | None = None

    selected_files: list[str] = Field(
        default_factory=list
    )

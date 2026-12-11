from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    issue: str = Field(
        min_length=10,
        max_length=10000
    )


class TaskResponse(BaseModel):
    status: str
    issue: str
    analysis: str
    plan: str
    execution_time: float

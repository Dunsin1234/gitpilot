from uuid import UUID
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RepairRequest(BaseModel):

    case_id: str = Field(
        min_length=1,
        max_length=100
    )


class RepairAccepted(BaseModel):

    task_id: UUID
    status: Literal["accepted"] = "accepted"


class RepairSummary(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    issue: str
    status: str
    attempts: int

    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class RepairDetail(RepairSummary):

    payload: dict
    result: dict | None
    error: str | None
    updated_at: datetime


class TaskEventResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_id: UUID

    from_status: str | None
    to_status: str

    message: str | None
    created_at: datetime


class RepairCaseResponse(BaseModel):

    case_id: str
    name: str
    issue: str
    test_count: int

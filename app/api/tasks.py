import time
import logging

from fastapi import APIRouter, HTTPException

from app.models.task import TaskRequest, TaskResponse
from app.workflows.pipeline import workflow


router = APIRouter(
    prefix="/api/v1/tasks",
    tags=["Tasks"]
)

logger = logging.getLogger(__name__)


@router.post("/analyze", response_model=TaskResponse)
def analyze_task(request: TaskRequest):

    start = time.perf_counter()

    try:
        result = workflow.invoke({
            "issue": request.issue
        })

        execution_time = time.perf_counter() - start

        return TaskResponse(
            status="completed",
            issue=result["issue"],
            analysis=result["analysis"],
            plan=result["plan"],
            execution_time=round(execution_time, 2)
        )

    except Exception:
        logger.exception("Task execution failed")

        raise HTTPException(
            status_code=500,
            detail="Task execution failed"
        )

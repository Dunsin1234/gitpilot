from app.services.task_store import (
    QueueCapacityExceeded,
    QueueAdmissionUnavailable
)

from fastapi import Depends
from app.security.abuse import require_repair_budget

from uuid import UUID
from pathlib import Path

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    Response
)

from app.models.repair import (
    RepairRequest,
    RepairAccepted,
    RepairSummary,
    RepairDetail,
    TaskEventResponse,
    RepairCaseResponse
)

from app.services.repair_jobs import (
    submit_repair,
    UnknownRepairCase,
    DispatchUncertain
)

from app.services.task_store import (
    get_task,
    list_tasks,
    get_task_events
)


router = APIRouter(
    prefix="/api/v1/repairs",
    tags=["Repairs"]
)


@router.get(
    "/cases",
    response_model=list[RepairCaseResponse]
)
def available_cases():

    from benchmarks.repair_cases import CASES

    return [
        {
            "case_id": Path(case["path"]).stem,
            "name": case["name"],
            "issue": case["issue"],
            "test_count": case["test_count"]
        }
        for case in CASES
    ]


@router.post(
    "",
    response_model=RepairAccepted,
    status_code=202,
    dependencies=[Depends(require_repair_budget)]
)
def create_repair(
    request: RepairRequest,
    response: Response
):

    try:

        task_id = submit_repair(
            request.case_id
        )

    except QueueCapacityExceeded:
        raise HTTPException(
            status_code=503,
            detail="Repair queue is at capacity. Try again later.",
            headers={"Retry-After": "10"}
        ) from None

    except QueueAdmissionUnavailable:
        raise HTTPException(
            status_code=503,
            detail="Queue admission service unavailable"
        ) from None

    except UnknownRepairCase as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except DispatchUncertain as error:

        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Task created but dispatch "
                    "could not be confirmed"
                ),
                "task_id": error.task_id,
                "status_url": (
                    f"/api/v1/repairs/{error.task_id}"
                )
            }
        ) from error

    response.headers["Location"] = (
        f"/api/v1/repairs/{task_id}"
    )

    return {
        "task_id": task_id,
        "status": "accepted"
    }


@router.get(
    "",
    response_model=list[RepairSummary]
)
def repair_history(
    limit: int = Query(
        default=20,
        ge=1,
        le=100
    )
):

    return list_tasks(limit)


@router.get(
    "/{task_id}",
    response_model=RepairDetail
)
def repair_status(task_id: UUID):

    task = get_task(task_id)

    if task is None:

        raise HTTPException(
            status_code=404,
            detail="Repair task not found"
        )

    return task


@router.get(
    "/{task_id}/events",
    response_model=list[TaskEventResponse]
)
def repair_events(task_id: UUID):

    if get_task(task_id) is None:

        raise HTTPException(
            status_code=404,
            detail="Repair task not found"
        )

    return get_task_events(task_id)

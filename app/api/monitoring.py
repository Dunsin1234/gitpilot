from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.services.monitoring import (
    check_dependencies,
    get_system_metrics,
    find_stalled_tasks
)


router = APIRouter(
    tags=["System Monitoring"]
)


@router.get("/ready")
def readiness():

    result = check_dependencies()

    return JSONResponse(
        content=result,
        status_code=(
            200 if result["status"] == "ready"
            else 503
        )
    )


@router.get("/api/v1/system/metrics")
def system_metrics():

    return get_system_metrics()


@router.get("/api/v1/system/stalled")
def stalled_tasks(
    minutes: int = Query(
        default=5,
        ge=1,
        le=1440
    )
):

    return find_stalled_tasks(minutes)

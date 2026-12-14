import time
import logging
import subprocess
import httpx

from fastapi import APIRouter, HTTPException, Depends
from app.security.abuse import require_analysis_budget

from app.models.task import (
    TaskRequest,
    TaskResponse,
    GitHubIssueRequest
)

from app.services.github import (
    fetch_issue,
    format_issue
)

from app.services.repository import (
    validate_repository_url
)

from app.workflows.pipeline import workflow


router = APIRouter(
    prefix="/api/v1/tasks",
    tags=["Tasks"]
)

logger = logging.getLogger(__name__)


def execute_workflow(
    issue: str,
    repository_url: str | None = None
) -> TaskResponse:

    start = time.perf_counter()

    payload = {"issue": issue}

    if repository_url:
        payload["repository_url"] = repository_url

    try:
        result = workflow.invoke(payload)

        context = result.get("repository_context", {})

        return TaskResponse(
            status="completed",
            issue=result["issue"],
            analysis=result["analysis"],
            plan=result["plan"],
            execution_time=round(
                time.perf_counter() - start, 2
            ),
            repository_url=context.get(
                "repository_url"
            ),
            commit=context.get("commit"),
            selected_files=[
                file["path"]
                for file in context.get("files", [])
            ]
        )

    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired
    ):
        logger.exception("Repository inspection failed")

        raise HTTPException(
            status_code=502,
            detail="Repository inspection failed"
        )

    except Exception:
        logger.exception("Workflow execution failed")

        raise HTTPException(
            status_code=500,
            detail="Task execution failed"
        )


@router.post(
    "/analyze",
    response_model=TaskResponse,
    dependencies=[Depends(require_analysis_budget)]
)
def analyze_task(request: TaskRequest):

    if request.repository_url is not None:
        try:
            validate_repository_url(
                request.repository_url
            )
        except ValueError as e:
            raise HTTPException(
                status_code=400,
                detail=str(e)
            )

    return execute_workflow(
        request.issue,
        request.repository_url
    )


@router.post(
    "/github-issue",
    response_model=TaskResponse,
    dependencies=[Depends(require_analysis_budget)]
)
def analyze_github_issue(request: GitHubIssueRequest):

    try:
        issue = fetch_issue(request.issue_url)

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except httpx.HTTPStatusError as e:

        status = e.response.status_code

        if status == 404:
            raise HTTPException(
                status_code=404,
                detail="GitHub issue not found"
            )

        if status in {403, 429}:
            raise HTTPException(
                status_code=503,
                detail="GitHub access restricted or rate limited"
            )

        raise HTTPException(
            status_code=502,
            detail="GitHub API request failed"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to GitHub"
        )

    return execute_workflow(
        format_issue(issue),
        issue["repository_url"]
    )

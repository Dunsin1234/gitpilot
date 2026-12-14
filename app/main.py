from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Depends

from app.security.auth import require_owner

from app.api.monitoring import router as monitoring_router
from app.api.tasks import router as task_router
from app.api.repairs import router as repairs_router


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(
    title="Gitpilot",
    description=(
        "Autonomous Multi-Agent "
        "Software Engineering Platform"
    ),
    version="0.1.0"
)


protected = [Depends(require_owner)]

app.include_router(
    task_router,
    dependencies=protected
)

app.include_router(
    repairs_router,
    dependencies=protected
)

app.include_router(
    monitoring_router,
    dependencies=protected
)


@app.get("/")
def root():
    return {
        "name": "Gitpilot",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/api/v1/auth/me")
def current_identity(
    identity=Depends(require_owner)
):
    return identity


@app.get("/agents")
def get_agents():
    return {
        "active": [
            "analysis",
            "planning",
            "coding",
            "testing",
            "debugging",
            "review",
            "supervisor"
        ],
        "planned": []
    }

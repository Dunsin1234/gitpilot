from fastapi import FastAPI
from app.api.monitoring import router as monitoring_router
from app.api.tasks import router as task_router
from app.api.repairs import router as repairs_router


app = FastAPI(
    title="DevPilot AI",
    description="Autonomous Multi-Agent Software Engineering Platform",
    version="0.1.0"
)

app.include_router(task_router)
app.include_router(repairs_router)
app.include_router(monitoring_router)


@app.get("/")
def root():
    return {
        "name": "DevPilot AI",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/agents")
def get_agents():
    return {
        "active": [
            "analysis",
            "planning"
        ],
        "planned": [
            "coding",
            "testing",
            "debugging",
            "review",
            "supervisor"
        ]
    }

from fastapi import FastAPI

from app.api import health

app = FastAPI(title="AI Service Orchestrator")
app.include_router(health.router)

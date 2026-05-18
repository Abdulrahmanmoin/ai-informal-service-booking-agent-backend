from fastapi import FastAPI

from app.api import health
from app.modules.bookings.router import router as bookings_router
from app.modules.providers.router import router as providers_router

app = FastAPI(title="AI Service Orchestrator")
app.include_router(health.router)
app.include_router(providers_router)
app.include_router(bookings_router)

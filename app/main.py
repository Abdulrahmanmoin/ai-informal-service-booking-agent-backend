from fastapi import FastAPI

from app.api import health
from app.modules.auth.routers import router as auth_router
from app.modules.users.router import router as users_router
from app.modules.chat.router import router as chat_router
from app.modules.notifications.router import router as notifications_router
from app.modules.service_requests.router import router as service_requests_router
from app.modules.bookings.router import router as bookings_router
from app.modules.providers.router import router as providers_router

app = FastAPI(title="AI Service Orchestrator")
app.include_router(health.router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(chat_router)
app.include_router(notifications_router)
app.include_router(service_requests_router, prefix="/api/v1/service-requests", tags=["service-requests"])
app.include_router(providers_router)
app.include_router(bookings_router)

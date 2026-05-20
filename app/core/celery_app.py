import os
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

# Default local Redis URL
REDIS_URL = settings.REDIS_URL

celery_app = Celery(    
    "celery_worker",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.modules.auth.email"]
)

# Enterprise configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,              # Acknowledge AFTER execution, not before
    task_reject_on_worker_lost=True,  # Re-queue if the worker dies unexpectedly
)
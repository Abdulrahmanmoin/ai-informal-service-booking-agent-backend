from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.core.db import get_session
from app.modules.auth.dependencies import get_current_active_user
from app.modules.users.models import User
from . import crud, schemas
from app.modules.matching.services import run_matching_for_request

router = APIRouter(prefix="/api/v1/service-requests", tags=["service-requests"])

@router.post("/", response_model=schemas.ServiceRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_service_request(
    *,
    db: AsyncSession = Depends(get_session),
    obj_in: schemas.ServiceRequestCreate,
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a new service request and trigger the matching engine.
    """
    request = await crud.create_service_request(db, obj_in=obj_in, customer_id=current_user.id)
    
    # Trigger Matching Engine
    # Note: In production, this would be a background task (Celery).
    # For the hackathon demo, we run it synchronously to show immediate results.
    await run_matching_for_request(db, request.id)
    
    # Refresh to get the updated status and AI reasoning
    await db.refresh(request)
    return request

@router.get("/", response_model=List[schemas.ServiceRequestResponse])
async def read_service_requests(
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user)
):
    """
    Retrieve service requests for the current user.
    """
    return await crud.get_customer_service_requests(db, customer_id=current_user.id)

@router.get("/{id}", response_model=schemas.ServiceRequestResponse)
async def read_service_request(
    *,
    db: AsyncSession = Depends(get_session),
    id: int,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get service request by ID.
    """
    service_request = await crud.get_service_request(db, id=id)
    if not service_request:
        raise HTTPException(status_code=404, detail="Service request not found")
    if service_request.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return service_request

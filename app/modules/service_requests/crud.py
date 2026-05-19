from uuid import UUID
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import ServiceRequest
from .schemas import ServiceRequestCreate, ServiceRequestUpdate

async def create_service_request(
    db: AsyncSession, 
    obj_in: ServiceRequestCreate, 
    customer_id: UUID
) -> ServiceRequest:
    db_obj = ServiceRequest(
        **obj_in.model_dump(),
        customer_id=customer_id
    )
    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj

async def get_service_request(db: AsyncSession, id: int) -> Optional[ServiceRequest]:
    return await db.get(ServiceRequest, id)

async def get_customer_service_requests(
    db: AsyncSession, 
    customer_id: UUID
) -> List[ServiceRequest]:
    statement = select(ServiceRequest).where(ServiceRequest.customer_id == customer_id)
    result = await db.execute(statement)
    return list(result.scalars().all())

async def update_service_request(
    db: AsyncSession, 
    db_obj: ServiceRequest, 
    obj_in: ServiceRequestUpdate
) -> ServiceRequest:
    update_data = obj_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_obj, field, value)
    
    await db.commit()
    await db.refresh(db_obj)
    return db_obj

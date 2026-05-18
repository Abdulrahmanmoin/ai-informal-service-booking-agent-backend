from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.providers import crud
from app.modules.providers.schemas import ProviderCreate, ProviderRead, ProviderUpdate

router = APIRouter(prefix="/providers", tags=["providers"])


@router.post("", response_model=ProviderRead, status_code=status.HTTP_201_CREATED)
async def create_provider(
    payload: ProviderCreate,
    session: AsyncSession = Depends(get_session),
) -> ProviderRead:
    return await crud.create_provider(session, payload)


@router.get("", response_model=list[ProviderRead])
async def list_providers(
    skip: int = 0,
    limit: int = Query(50, le=200),
    service_type: str | None = None,
    city: str | None = None,
    is_available: bool | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[ProviderRead]:
    return await crud.list_providers(
        session,
        skip=skip,
        limit=limit,
        service_type=service_type,
        city=city,
        is_available=is_available,
    )


@router.get("/{provider_id}", response_model=ProviderRead)
async def get_provider(
    provider_id: int,
    session: AsyncSession = Depends(get_session),
) -> ProviderRead:
    provider = await crud.get_provider(session, provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return provider


@router.patch("/{provider_id}", response_model=ProviderRead)
async def update_provider(
    provider_id: int,
    payload: ProviderUpdate,
    session: AsyncSession = Depends(get_session),
) -> ProviderRead:
    provider = await crud.get_provider(session, provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return await crud.update_provider(session, provider, payload)


@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_provider(
    provider_id: int,
    session: AsyncSession = Depends(get_session),
) -> None:
    provider = await crud.get_provider(session, provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    await crud.delete_provider(session, provider)

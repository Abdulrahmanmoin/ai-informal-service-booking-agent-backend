from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.providers.models import Provider
from app.modules.providers.schemas import ProviderCreate, ProviderUpdate


async def create_provider(session: AsyncSession, data: ProviderCreate) -> Provider:
    provider = Provider.model_validate(data)
    session.add(provider)
    await session.commit()
    await session.refresh(provider)
    return provider


async def get_provider(session: AsyncSession, provider_id: int) -> Provider | None:
    return await session.get(Provider, provider_id)


async def list_providers(
    session: AsyncSession,
    *,
    skip: int = 0,
    limit: int = 50,
    service_type: str | None = None,
    city: str | None = None,
    is_available: bool | None = None,
) -> list[Provider]:
    stmt = select(Provider)
    if service_type is not None:
        stmt = stmt.where(Provider.service_type == service_type)
    if city is not None:
        stmt = stmt.where(Provider.city == city)
    if is_available is not None:
        stmt = stmt.where(Provider.is_available == is_available)
    stmt = stmt.order_by(Provider.id).offset(skip).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update_provider(
    session: AsyncSession, provider: Provider, data: ProviderUpdate
) -> Provider:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(provider, key, value)
    session.add(provider)
    await session.commit()
    await session.refresh(provider)
    return provider


async def delete_provider(session: AsyncSession, provider: Provider) -> None:
    await session.delete(provider)
    await session.commit()

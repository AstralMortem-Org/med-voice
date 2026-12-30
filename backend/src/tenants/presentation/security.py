"""The clinic of the current request. Other modules may import this file."""

from typing import Annotated

from fastapi import Depends
from starlette.requests import HTTPConnection

from shared.infrastructure.config import get_config
from shared.infrastructure.db import get_engine
from tenants.application.handlers import ResolveTenantQuery, ResolveTenantQueryHandler
from tenants.application.ports import ITenantUnitOfWork
from tenants.domain.entities import Tenant
from tenants.infrastructure.uow import SATenantUnitOfWork


async def get_tenant_uow() -> ITenantUnitOfWork:
    return SATenantUnitOfWork(get_engine())


TenantUOWDep = Annotated[ITenantUnitOfWork, Depends(get_tenant_uow)]


async def get_tenant(connection: HTTPConnection, uow: TenantUOWDep) -> Tenant:
    handler = ResolveTenantQueryHandler(uow, get_config().BASE_DOMAIN)
    return await handler.handle(ResolveTenantQuery(connection.url.hostname or ""))


TenantDep = Annotated[Tenant, Depends(get_tenant)]

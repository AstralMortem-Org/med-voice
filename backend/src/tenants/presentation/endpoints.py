from fastapi import APIRouter, status

from shared.infrastructure.config import get_config
from tenants.application.handlers import (
    ResolveTenantQuery,
    ResolveTenantQueryHandler,
)
from tenants.presentation.schemas import TenantRead
from tenants.presentation.security import TenantDep, TenantUOWDep

router = APIRouter(prefix="/tenants", tags=["Tenants"])


@router.get("/current", response_model=TenantRead)
async def current(tenant: TenantDep):
    return tenant


@router.get("/certificate", status_code=status.HTTP_204_NO_CONTENT, include_in_schema=False)
async def allow_certificate(domain: str, uow: TenantUOWDep) -> None:
    """The web server asks this before it requests a TLS certificate for a domain."""
    if domain not in (get_config().BASE_DOMAIN, get_config().admin_domain):
        await ResolveTenantQueryHandler(uow, get_config().BASE_DOMAIN).handle(ResolveTenantQuery(domain))

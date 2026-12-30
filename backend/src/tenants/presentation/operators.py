"""The admin panel's access control. Other modules may import this file."""

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from starlette.requests import HTTPConnection

from clinic.presentation.providers import OperatorTokensDep
from shared.application.exceptions import NotFound
from shared.infrastructure.config import get_config
from tenants.application.exceptions import OperatorUnauthorized
from tenants.application.handlers import GetTenantQuery, GetTenantQueryHandler
from tenants.application.operators import AuthenticateOperatorQuery, AuthenticateOperatorQueryHandler
from tenants.domain.entities import Tenant
from tenants.presentation.security import TenantUOWDep

_bearer = OAuth2PasswordBearer("/api/v1/platform/login", auto_error=False)


async def on_admin_domain(connection: HTTPConnection) -> None:
    if connection.url.hostname != get_config().admin_domain:
        raise NotFound()


async def require_operator(
    token: Annotated[str | None, Depends(_bearer)], uow: TenantUOWDep, tokens: OperatorTokensDep
) -> None:
    if token is None:
        raise OperatorUnauthorized(msg="Потрібно увійти")
    await AuthenticateOperatorQueryHandler(uow, tokens).handle(AuthenticateOperatorQuery(token))


# For the whole router: the panel exists on its own domain and only for operators.
OPERATORS_ONLY = [Depends(on_admin_domain), Depends(require_operator)]


async def get_chosen_tenant(tenant_id: uuid.UUID, uow: TenantUOWDep) -> Tenant:
    return await GetTenantQueryHandler(uow).handle(GetTenantQuery(tenant_id))


ChosenTenantDep = Annotated[Tenant, Depends(get_chosen_tenant)]

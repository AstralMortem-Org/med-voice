from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from clinic.presentation.providers import HasherDep, OperatorTokensDep
from clinic.presentation.schemas import LoginResponse
from shared.presentation.rate_limit import RateLimit
from tenants.application.handlers import (
    AddAdminCommand,
    AddAdminCommandHandler,
    ListTenantsQuery,
    ListTenantsQueryHandler,
    RegisterTenantCommandHandler,
    UpdateTenantCommand,
    UpdateTenantCommandHandler,
)
from tenants.application.operators import OperatorLoginCommand, OperatorLoginCommandHandler
from tenants.presentation.operators import OPERATORS_ONLY, ChosenTenantDep, on_admin_domain
from tenants.presentation.schemas import ClinicRead, ClinicUpdate, TenantAdmin, TenantDetailRead, TenantRegister
from tenants.presentation.security import TenantUOWDep

login_router = APIRouter(prefix="/platform", tags=["Platform"], dependencies=[Depends(on_admin_domain)])
router = APIRouter(prefix="/platform/clinics", tags=["Platform"], dependencies=OPERATORS_ONLY)


@login_router.post("/login", response_model=LoginResponse, dependencies=[Depends(RateLimit(10, seconds=60))])
async def operator_login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    uow: TenantUOWDep,
    hasher: HasherDep,
    tokens: OperatorTokensDep,
):
    command = OperatorLoginCommand(form.username, form.password)
    return LoginResponse(access_token=await OperatorLoginCommandHandler(uow, hasher, tokens).handle(command))


@router.get("/", response_model=list[ClinicRead])
async def list_clinics(uow: TenantUOWDep):
    rows = await ListTenantsQueryHandler(uow).handle(ListTenantsQuery())
    return [
        ClinicRead(**TenantDetailRead.model_validate(tenant).model_dump(), statistics=statistics)  # type: ignore[arg-type]
        for tenant, statistics in rows
    ]


@router.post("/", response_model=TenantDetailRead, status_code=status.HTTP_201_CREATED)
async def create_clinic(body: TenantRegister, uow: TenantUOWDep, hasher: HasherDep):
    return await RegisterTenantCommandHandler(uow, hasher).handle(body.to_dto())


@router.patch("/{tenant_id}", response_model=TenantDetailRead)
async def update_clinic(tenant: ChosenTenantDep, body: ClinicUpdate, uow: TenantUOWDep):
    """A suspended clinic keeps its data, but nobody can log in or use it."""
    return await UpdateTenantCommandHandler(uow).handle(UpdateTenantCommand(tenant.tenant_id, body.changes()))


@router.post("/{tenant_id}/admins", status_code=status.HTTP_204_NO_CONTENT)
async def add_clinic_admin(tenant: ChosenTenantDep, body: TenantAdmin, uow: TenantUOWDep, hasher: HasherDep) -> None:
    command = AddAdminCommand(tenant, body.to_person(), body.password)
    await AddAdminCommandHandler(uow, hasher).handle(command)

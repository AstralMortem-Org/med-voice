from typing import Annotated

from fastapi import APIRouter, Query

from speech.application.handlers import (
    GetStatusQuery,
    GetStatusQueryHandler,
    GetUsageQuery,
    GetUsageQueryHandler,
    ListModelsQuery,
    ListModelsQueryHandler,
    SelectModelCommand,
    SelectModelCommandHandler,
)
from speech.presentation.providers import EngineDep, UsageDep
from speech.presentation.schemas import AsrModelRead, AsrSelect, AsrStatus, UsageReport
from tenants.presentation.operators import OPERATORS_ONLY, ChosenTenantDep
from tenants.presentation.security import TenantUOWDep

router = APIRouter(prefix="/platform", tags=["Platform"], dependencies=OPERATORS_ONLY)


@router.get("/usage", response_model=UsageReport)
async def get_usage_report(usage: UsageDep, days: Annotated[int, Query(ge=1, le=366)] = 30):
    items = await GetUsageQueryHandler(usage).handle(GetUsageQuery(days))
    return {"is_enabled": usage.is_enabled, "items": items}


@router.get("/clinics/{tenant_id}/asr/", response_model=AsrStatus)
async def get_clinic_model(tenant: ChosenTenantDep, engine: EngineDep):
    return await GetStatusQueryHandler(engine).handle(GetStatusQuery(tenant))


@router.get("/clinics/{tenant_id}/asr/models", response_model=list[AsrModelRead])
async def list_clinic_models(tenant: ChosenTenantDep, engine: EngineDep):
    return await ListModelsQueryHandler(engine).handle(ListModelsQuery())


@router.put("/clinics/{tenant_id}/asr/", response_model=AsrStatus)
async def select_clinic_model(tenant: ChosenTenantDep, body: AsrSelect, uow: TenantUOWDep, engine: EngineDep):
    await SelectModelCommandHandler(uow, engine).handle(SelectModelCommand(tenant, body.name))
    return await GetStatusQueryHandler(engine).handle(GetStatusQuery(tenant))

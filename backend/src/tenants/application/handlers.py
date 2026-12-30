import uuid
from dataclasses import dataclass
from typing import Any

from clinic.application.ports import IHasher
from clinic.domain.entities import ADMIN_ROLE_ID, Doctor
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from tenants.application.exceptions import TenantNotFound, TenantSuspended
from tenants.application.ports import ClinicStatistics, ITenantUnitOfWork
from tenants.domain.entities import Tenant, TenantSlug


async def load_tenant(uow: ITenantUnitOfWork, tenant_id: uuid.UUID) -> Tenant:
    tenant = await uow.tenants.get(tenant_id)
    if tenant is None:
        raise TenantNotFound(msg="Клініку не знайдено")
    return tenant


@dataclass(slots=True, frozen=True)
class RegisterTenantCommand(Command):
    slug: TenantSlug
    name: str
    admin: dict[str, Any]
    password: str


class RegisterTenantCommandHandler(CommandHandler[RegisterTenantCommand, Tenant]):
    def __init__(self, uow: ITenantUnitOfWork, hasher: IHasher):
        self._uow = uow
        self._hasher = hasher

    async def handle(self, cmd: RegisterTenantCommand) -> Tenant:
        tenant = Tenant(slug=cmd.slug.value, name=cmd.name)
        admin = Doctor(**cmd.admin, role_id=ADMIN_ROLE_ID, hashed_password=await self._hasher.hash(cmd.password))
        async with self._uow:
            await self._uow.provision(tenant)
            await self._uow.add_doctor(admin)
            await self._uow.commit()
        return tenant


@dataclass(slots=True, frozen=True)
class AddAdminCommand(Command):
    tenant: Tenant
    admin: dict[str, Any]
    password: str


class AddAdminCommandHandler(CommandHandler[AddAdminCommand, None]):
    """Another administrator, for example when the only one lost the password."""

    def __init__(self, uow: ITenantUnitOfWork, hasher: IHasher):
        self._uow = uow
        self._hasher = hasher

    async def handle(self, cmd: AddAdminCommand) -> None:
        admin = Doctor(**cmd.admin, role_id=ADMIN_ROLE_ID, hashed_password=await self._hasher.hash(cmd.password))
        async with self._uow:
            await self._uow.open_clinic(cmd.tenant)
            await self._uow.add_doctor(admin)
            await self._uow.commit()


@dataclass(slots=True, frozen=True)
class UpdateTenantCommand(Command):
    tenant_id: uuid.UUID
    changes: dict[str, Any]


class UpdateTenantCommandHandler(CommandHandler[UpdateTenantCommand, Tenant]):
    def __init__(self, uow: ITenantUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UpdateTenantCommand) -> Tenant:
        async with self._uow:
            tenant = await load_tenant(self._uow, cmd.tenant_id)
            for name, value in cmd.changes.items():
                setattr(tenant, name, value)
            await self._uow.commit()
            return tenant


@dataclass(slots=True, frozen=True)
class GetTenantQuery(Query):
    tenant_id: uuid.UUID


class GetTenantQueryHandler(QueryHandler[GetTenantQuery, Tenant]):
    def __init__(self, uow: ITenantUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetTenantQuery) -> Tenant:
        async with self._uow:
            return await load_tenant(self._uow, query.tenant_id)


@dataclass(slots=True, frozen=True)
class ListTenantsQuery(Query):
    pass


class ListTenantsQueryHandler(QueryHandler[ListTenantsQuery, list[tuple[Tenant, ClinicStatistics]]]):
    def __init__(self, uow: ITenantUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListTenantsQuery) -> list[tuple[Tenant, ClinicStatistics]]:
        async with self._uow:
            tenants = await self._uow.tenants.list()
            statistics = await self._uow.statistics(tenants)
        return [(tenant, statistics[tenant.tenant_id]) for tenant in tenants]


@dataclass(slots=True, frozen=True)
class AdoptClinicCommand(Command):
    slug: TenantSlug
    name: str
    asr_model: str | None = None


class AdoptClinicCommandHandler(CommandHandler[AdoptClinicCommand, Tenant]):
    """Turns a single-clinic installation into the first tenant."""

    def __init__(self, uow: ITenantUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: AdoptClinicCommand) -> Tenant:
        tenant = Tenant(slug=cmd.slug.value, name=cmd.name, asr_model=cmd.asr_model)
        async with self._uow:
            await self._uow.provision(tenant, adopt_public=True)
            await self._uow.commit()
        return tenant


@dataclass(slots=True, frozen=True)
class ResolveTenantQuery(Query):
    host: str


class ResolveTenantQueryHandler(QueryHandler[ResolveTenantQuery, Tenant]):
    def __init__(self, uow: ITenantUnitOfWork, base_domain: str):
        self._uow = uow
        self._base_domain = base_domain

    async def handle(self, query: ResolveTenantQuery) -> Tenant:
        slug, _, domain = query.host.lower().partition(".")
        if domain != self._base_domain:
            raise TenantNotFound({"host": query.host}, msg="Клініку за цією адресою не знайдено")
        async with self._uow:
            tenant = await self._uow.tenants.get_by_slug(slug)
        if tenant is None:
            raise TenantNotFound({"host": query.host}, msg="Клініку за цією адресою не знайдено")
        if not tenant.is_active:
            raise TenantSuspended(msg="Доступ клініки призупинено. Зверніться до адміністратора MedVoice")
        return tenant

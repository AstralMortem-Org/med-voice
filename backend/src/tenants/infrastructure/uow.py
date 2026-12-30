import asyncio
import uuid
from collections.abc import Sequence

from sqlalchemy import select, text
from sqlalchemy.schema import CreateSchema

from clinic.domain.entities import Doctor
from shared.application.exceptions import Conflict
from shared.infrastructure.db import SARepository, SAUnitOfWork
from shared.infrastructure.migrate import upgrade
from tenants.application.ports import ClinicStatistics, IOperatorRepository, ITenantRepository, ITenantUnitOfWork
from tenants.domain.entities import Operator, Tenant
from tenants.infrastructure.orm import operators, tenants

# Alembic keeps the running migration in module globals, so only one may run at a time.
_migrating = asyncio.Lock()


class SATenantRepository(SARepository[Tenant, uuid.UUID], ITenantRepository):
    entity = Tenant

    async def get_by_slug(self, slug: str) -> Tenant | None:
        return await self._session.scalar(select(Tenant).where(tenants.c.slug == slug))

    async def list(self) -> list[Tenant]:
        return list(await self._session.scalars(select(Tenant).order_by(tenants.c.slug)))


class SAOperatorRepository(SARepository[Operator, uuid.UUID], IOperatorRepository):
    entity = Operator

    async def get_by_email(self, email: str) -> Operator | None:
        return await self._session.scalar(select(Operator).where(operators.c.email == email))


class SATenantUnitOfWork(SAUnitOfWork, ITenantUnitOfWork):
    @property
    def tenants(self) -> SATenantRepository:
        return SATenantRepository(self.session)

    @property
    def operators(self) -> SAOperatorRepository:
        return SAOperatorRepository(self.session)

    async def statistics(self, tenants: Sequence[Tenant]) -> dict[uuid.UUID, ClinicStatistics]:
        if not tenants:
            return {}
        # Schema names are safe: TenantSlug allows only letters, digits and hyphens.
        rows = await self.session.execute(
            text(
                " UNION ALL ".join(
                    f"""SELECT {number}, (SELECT count(*) FROM "{t.schema}".doctors),
                    (SELECT count(*) FROM "{t.schema}".patients), (SELECT count(*) FROM "{t.schema}".medical_records),
                    (SELECT coalesce(sum(audio_duration), 0) FROM "{t.schema}".medical_record_transcriptions),
                    (SELECT max(created_at) FROM "{t.schema}".medical_records)"""
                    for number, t in enumerate(tenants)
                )
            )
        )
        return {tenants[number].tenant_id: ClinicStatistics(*values) for number, *values in rows}

    async def open_clinic(self, tenant: Tenant) -> None:
        await self.session.connection(execution_options={"schema_translate_map": {None: tenant.schema}})

    async def provision(self, tenant: Tenant, *, adopt_public: bool = False) -> None:
        # Everything, including the new tables, is one transaction: a failure leaves nothing behind.
        await self.open_clinic(tenant)
        connection = await self.session.connection()
        await self.tenants.add(tenant)
        if adopt_public:
            if not await connection.scalar(text("SELECT to_regclass('public.doctors') IS NOT NULL")):
                raise Conflict(msg="There is no single-clinic data in the public schema")
            await connection.execute(text(f'ALTER SCHEMA public RENAME TO "{tenant.schema}"'))
            await connection.execute(CreateSchema("public"))
        else:
            await connection.execute(CreateSchema(tenant.schema))
        async with _migrating:
            await connection.run_sync(upgrade, "clinic", tenant.schema)

    async def add_doctor(self, doctor: Doctor) -> None:
        self.session.add(doctor)
        await self.session.flush()

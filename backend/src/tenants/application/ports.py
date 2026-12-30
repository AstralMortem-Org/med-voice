import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from clinic.domain.entities import Doctor
from shared.application.uow import IUnitOfWork
from tenants.domain.entities import Operator, Tenant


class ITenantRepository(Protocol):
    async def get(self, id: uuid.UUID) -> Tenant | None: ...
    async def get_by_slug(self, slug: str) -> Tenant | None: ...
    async def list(self) -> list[Tenant]: ...


class IOperatorRepository(Protocol):
    async def get(self, id: uuid.UUID) -> Operator | None: ...
    async def add(self, entity: Operator) -> None: ...
    async def get_by_email(self, email: str) -> Operator | None: ...


@dataclass(slots=True, frozen=True)
class ClinicStatistics:
    """Only totals: operators do not see medical data."""

    doctors: int = 0
    patients: int = 0
    records: int = 0
    audio_seconds: int = 0
    last_record_at: datetime | None = None


class ITenantUnitOfWork(IUnitOfWork, Protocol):
    @property
    def tenants(self) -> ITenantRepository: ...

    @property
    def operators(self) -> IOperatorRepository: ...

    async def statistics(self, tenants: Sequence[Tenant]) -> dict[uuid.UUID, ClinicStatistics]: ...

    async def open_clinic(self, tenant: Tenant) -> None:
        """Must come first in the transaction. `add_doctor` then adds to this clinic."""
        ...

    async def provision(self, tenant: Tenant, *, adopt_public: bool = False) -> None:
        """Add the tenant with its own schema: a new one, or the data of a single-clinic installation."""
        ...

    async def add_doctor(self, doctor: Doctor) -> None:
        """Add a doctor to the clinic that was provisioned or opened."""
        ...

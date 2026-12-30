import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from clinic.domain.entities import Department, Doctor, MedicalRecord, Patient, Permission, Role, Transcription
from shared.domain.pagination import Page, PageParams


@dataclass(slots=True, frozen=True)
class RecordFilter:
    patient_id: uuid.UUID | None = None
    doctor_id: uuid.UUID | None = None
    department_id: int | None = None
    since: datetime | None = None
    before: datetime | None = None


class IRepository[E, ID](Protocol):
    async def get(self, id: ID) -> E | None: ...
    async def add(self, entity: E) -> None: ...
    async def delete(self, entity: E) -> None: ...


class IDepartmentRepository(IRepository[Department, int], Protocol):
    async def list(self, page: PageParams) -> Page[Department]: ...


class IRoleRepository(IRepository[Role, int], Protocol):
    async def list(self, page: PageParams) -> Page[Role]: ...


class IPermissionRepository(Protocol):
    async def get_many(self, ids: Collection[int]) -> list[Permission]: ...
    async def list(self, page: PageParams) -> Page[Permission]: ...


class IDoctorRepository(IRepository[Doctor, uuid.UUID], Protocol):
    async def get_for_auth(self, id: uuid.UUID) -> Doctor | None:
        """Without the patients: this runs on every request."""
        ...

    async def get_by_login(self, login: str) -> Doctor | None: ...
    async def search(self, text: str, page: PageParams) -> Page[Doctor]: ...


class IPatientRepository(IRepository[Patient, uuid.UUID], Protocol):
    async def search(self, text: str, page: PageParams) -> Page[Patient]: ...


class IRecordRepository(IRepository[MedicalRecord, uuid.UUID], Protocol):
    async def find(self, filter: RecordFilter, page: PageParams) -> Page[MedicalRecord]: ...


class ITranscriptionRepository(Protocol):
    async def get(self, id: tuple[int, uuid.UUID]) -> Transcription | None: ...
    async def add(self, entity: Transcription) -> None: ...
    async def delete(self, entity: Transcription) -> None: ...
    async def list(self, record_id: uuid.UUID, page: PageParams) -> Page[Transcription]: ...

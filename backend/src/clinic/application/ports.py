import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from typing import Protocol

from clinic.domain.repository import (
    IDepartmentRepository,
    IDoctorRepository,
    IPatientRepository,
    IPermissionRepository,
    IRecordRepository,
    IRoleRepository,
    ITranscriptionRepository,
)
from shared.application.uow import IUnitOfWork


class IClinicUnitOfWork(IUnitOfWork, Protocol):
    """A transaction in the data of one clinic."""

    @property
    def departments(self) -> IDepartmentRepository: ...
    @property
    def roles(self) -> IRoleRepository: ...
    @property
    def permissions(self) -> IPermissionRepository: ...
    @property
    def doctors(self) -> IDoctorRepository: ...
    @property
    def patients(self) -> IPatientRepository: ...
    @property
    def records(self) -> IRecordRepository: ...
    @property
    def transcriptions(self) -> ITranscriptionRepository: ...


class IHasher(Protocol):
    async def hash(self, password: str) -> str: ...

    async def verify(self, password: str, hashed: str | None) -> tuple[bool, str | None]:
        """Whether the password matches, and a new hash if the old one is outdated. `None` costs the
        same as a real check, so unknown accounts can't be told apart by response time."""
        ...


class ITokens(Protocol):
    """Tokens of one clinic; another clinic's token is invalid here."""

    def create(self, doctor_id: uuid.UUID) -> str: ...
    def decode(self, token: str) -> uuid.UUID: ...


@dataclass(slots=True, frozen=True)
class StoredFile:
    file_path: str
    file_name: str
    size: int
    duration: int | None


class IMediaStorage(Protocol):
    """Files of one clinic."""

    async def save(self, folder: str, name: str, chunks: AsyncIterator[bytes]) -> StoredFile: ...
    def open(self, path: str) -> Iterator[bytes] | None:
        """The content in parts, or None if there is no such file."""
        ...

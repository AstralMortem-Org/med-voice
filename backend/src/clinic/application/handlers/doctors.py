import uuid
from dataclasses import dataclass
from typing import Any

from clinic.application.exceptions import ItemNotFound
from clinic.application.ports import IClinicUnitOfWork, IHasher
from clinic.domain.entities import DOCTOR_ROLE_ID, Doctor
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from shared.domain.pagination import Page, PageParams


async def load_doctor(uow: IClinicUnitOfWork, doctor_id: uuid.UUID) -> Doctor:
    doctor = await uow.doctors.get(doctor_id)
    if doctor is None:
        raise ItemNotFound({"doctor_id": str(doctor_id)}, msg="Лікаря не знайдено")
    return doctor


@dataclass(slots=True, frozen=True)
class ListDoctorsQuery(Query):
    search: str
    page: PageParams


class ListDoctorsQueryHandler(QueryHandler[ListDoctorsQuery, Page[Doctor]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListDoctorsQuery) -> Page[Doctor]:
        async with self._uow:
            return await self._uow.doctors.search(query.search, query.page)


@dataclass(slots=True, frozen=True)
class GetDoctorQuery(Query):
    doctor_id: uuid.UUID


class GetDoctorQueryHandler(QueryHandler[GetDoctorQuery, Doctor]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetDoctorQuery) -> Doctor:
        async with self._uow:
            return await load_doctor(self._uow, query.doctor_id)


@dataclass(slots=True, frozen=True)
class CreateDoctorCommand(Command):
    actor: Doctor
    doctor: dict[str, Any]
    password: str
    role_id: int | None = None


class CreateDoctorCommandHandler(CommandHandler[CreateDoctorCommand, Doctor]):
    def __init__(self, uow: IClinicUnitOfWork, hasher: IHasher):
        self._uow = uow
        self._hasher = hasher

    async def handle(self, cmd: CreateDoctorCommand) -> Doctor:
        # Others may add doctors too, but not choose their role.
        role_id = cmd.role_id if cmd.role_id is not None and cmd.actor.manages_roles else DOCTOR_ROLE_ID
        doctor = Doctor(**cmd.doctor, role_id=role_id, hashed_password=await self._hasher.hash(cmd.password))
        async with self._uow:
            await self._uow.doctors.add(doctor)
            await self._uow.commit()
            return await load_doctor(self._uow, doctor.doctor_id)


@dataclass(slots=True, frozen=True)
class UpdateDoctorCommand(Command):
    actor: Doctor
    doctor_id: uuid.UUID
    changes: dict[str, Any]


class UpdateDoctorCommandHandler(CommandHandler[UpdateDoctorCommand, Doctor]):
    def __init__(self, uow: IClinicUnitOfWork, hasher: IHasher):
        self._uow = uow
        self._hasher = hasher

    async def handle(self, cmd: UpdateDoctorCommand) -> Doctor:
        cmd.actor.check_may_edit(cmd.doctor_id, cmd.changes)
        changes = dict(cmd.changes)
        if password := changes.pop("password", None):
            changes["hashed_password"] = await self._hasher.hash(password)
        async with self._uow:
            doctor = await load_doctor(self._uow, cmd.doctor_id)
            doctor.change(changes)
            await self._uow.commit()
            return await load_doctor(self._uow, cmd.doctor_id)


@dataclass(slots=True, frozen=True)
class DeleteDoctorCommand(Command):
    actor: Doctor
    doctor_id: uuid.UUID


class DeleteDoctorCommandHandler(CommandHandler[DeleteDoctorCommand, None]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteDoctorCommand) -> None:
        async with self._uow:
            doctor = await load_doctor(self._uow, cmd.doctor_id)
            cmd.actor.check_may_delete(doctor)
            await self._uow.doctors.delete(doctor)
            await self._uow.commit()

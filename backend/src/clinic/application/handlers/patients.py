import uuid
from dataclasses import dataclass
from typing import Any

from clinic.application.exceptions import ItemNotFound
from clinic.application.ports import IClinicUnitOfWork
from clinic.domain.entities import Patient
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from shared.domain.pagination import Page, PageParams


async def load_patient(uow: IClinicUnitOfWork, patient_id: uuid.UUID) -> Patient:
    patient = await uow.patients.get(patient_id)
    if patient is None:
        raise ItemNotFound({"patient_id": str(patient_id)}, msg="Пацієнта не знайдено")
    return patient


def without_empty_email(fields: dict[str, Any]) -> dict[str, Any]:
    # Emails are unique, so two empty strings would conflict.
    return fields | {"email": None} if fields.get("email") == "" else fields


@dataclass(slots=True, frozen=True)
class ListPatientsQuery(Query):
    search: str
    page: PageParams


class ListPatientsQueryHandler(QueryHandler[ListPatientsQuery, Page[Patient]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListPatientsQuery) -> Page[Patient]:
        async with self._uow:
            return await self._uow.patients.search(query.search, query.page)


@dataclass(slots=True, frozen=True)
class GetPatientQuery(Query):
    patient_id: uuid.UUID


class GetPatientQueryHandler(QueryHandler[GetPatientQuery, Patient]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetPatientQuery) -> Patient:
        async with self._uow:
            return await load_patient(self._uow, query.patient_id)


@dataclass(slots=True, frozen=True)
class CreatePatientCommand(Command):
    patient: dict[str, Any]


class CreatePatientCommandHandler(CommandHandler[CreatePatientCommand, Patient]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreatePatientCommand) -> Patient:
        patient = Patient(**without_empty_email(cmd.patient))
        async with self._uow:
            await self._uow.patients.add(patient)
            await self._uow.commit()
            return patient


@dataclass(slots=True, frozen=True)
class UpdatePatientCommand(Command):
    patient_id: uuid.UUID
    changes: dict[str, Any]


class UpdatePatientCommandHandler(CommandHandler[UpdatePatientCommand, Patient]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UpdatePatientCommand) -> Patient:
        async with self._uow:
            patient = await load_patient(self._uow, cmd.patient_id)
            patient.change(without_empty_email(cmd.changes))
            await self._uow.commit()
            return patient


@dataclass(slots=True, frozen=True)
class DeletePatientCommand(Command):
    patient_id: uuid.UUID


class DeletePatientCommandHandler(CommandHandler[DeletePatientCommand, None]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeletePatientCommand) -> None:
        async with self._uow:
            await self._uow.patients.delete(await load_patient(self._uow, cmd.patient_id))
            await self._uow.commit()

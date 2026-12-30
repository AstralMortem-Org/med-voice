from dataclasses import dataclass
from typing import Any

from clinic.application.exceptions import ItemNotFound
from clinic.application.ports import IClinicUnitOfWork
from clinic.domain.entities import Department
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from shared.domain.pagination import Page, PageParams


async def load_department(uow: IClinicUnitOfWork, department_id: int) -> Department:
    department = await uow.departments.get(department_id)
    if department is None:
        raise ItemNotFound({"department_id": department_id}, msg="Відділення не знайдено")
    return department


@dataclass(slots=True, frozen=True)
class ListDepartmentsQuery(Query):
    page: PageParams


class ListDepartmentsQueryHandler(QueryHandler[ListDepartmentsQuery, Page[Department]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListDepartmentsQuery) -> Page[Department]:
        async with self._uow:
            return await self._uow.departments.list(query.page)


@dataclass(slots=True, frozen=True)
class GetDepartmentQuery(Query):
    department_id: int


class GetDepartmentQueryHandler(QueryHandler[GetDepartmentQuery, Department]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetDepartmentQuery) -> Department:
        async with self._uow:
            return await load_department(self._uow, query.department_id)


@dataclass(slots=True, frozen=True)
class CreateDepartmentCommand(Command):
    department: dict[str, Any]


class CreateDepartmentCommandHandler(CommandHandler[CreateDepartmentCommand, Department]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateDepartmentCommand) -> Department:
        department = Department(**cmd.department)
        async with self._uow:
            await self._uow.departments.add(department)
            await self._uow.commit()
            return department


@dataclass(slots=True, frozen=True)
class UpdateDepartmentCommand(Command):
    department_id: int
    changes: dict[str, Any]


class UpdateDepartmentCommandHandler(CommandHandler[UpdateDepartmentCommand, Department]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UpdateDepartmentCommand) -> Department:
        async with self._uow:
            department = await load_department(self._uow, cmd.department_id)
            department.change(cmd.changes)
            await self._uow.commit()
            return department


@dataclass(slots=True, frozen=True)
class DeleteDepartmentCommand(Command):
    department_id: int


class DeleteDepartmentCommandHandler(CommandHandler[DeleteDepartmentCommand, None]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteDepartmentCommand) -> None:
        async with self._uow:
            await self._uow.departments.delete(await load_department(self._uow, cmd.department_id))
            await self._uow.commit()

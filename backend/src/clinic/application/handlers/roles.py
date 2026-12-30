from dataclasses import dataclass

from clinic.application.exceptions import ItemNotFound, UnknownPermission
from clinic.application.ports import IClinicUnitOfWork
from clinic.domain.entities import Permission, Role
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from shared.domain.pagination import Page, PageParams


async def load_role(uow: IClinicUnitOfWork, role_id: int) -> Role:
    role = await uow.roles.get(role_id)
    if role is None:
        raise ItemNotFound({"role_id": role_id}, msg="Роль не знайдено")
    return role


async def load_permissions(uow: IClinicUnitOfWork, ids: list[int]) -> list[Permission]:
    permissions = await uow.permissions.get_many(ids)
    if unknown := set(ids) - {p.permission_id for p in permissions}:
        raise UnknownPermission({"permission_ids": sorted(unknown)}, msg="Такого дозволу не існує")
    return permissions


@dataclass(slots=True, frozen=True)
class ListPermissionsQuery(Query):
    page: PageParams


class ListPermissionsQueryHandler(QueryHandler[ListPermissionsQuery, Page[Permission]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListPermissionsQuery) -> Page[Permission]:
        async with self._uow:
            return await self._uow.permissions.list(query.page)


@dataclass(slots=True, frozen=True)
class ListRolesQuery(Query):
    page: PageParams


class ListRolesQueryHandler(QueryHandler[ListRolesQuery, Page[Role]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListRolesQuery) -> Page[Role]:
        async with self._uow:
            return await self._uow.roles.list(query.page)


@dataclass(slots=True, frozen=True)
class GetRoleQuery(Query):
    role_id: int


class GetRoleQueryHandler(QueryHandler[GetRoleQuery, Role]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetRoleQuery) -> Role:
        async with self._uow:
            return await load_role(self._uow, query.role_id)


@dataclass(slots=True, frozen=True)
class CreateRoleCommand(Command):
    name: str
    permission_ids: list[int]


class CreateRoleCommandHandler(CommandHandler[CreateRoleCommand, Role]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateRoleCommand) -> Role:
        async with self._uow:
            role = Role(name=cmd.name, permissions=await load_permissions(self._uow, cmd.permission_ids))
            await self._uow.roles.add(role)
            await self._uow.commit()
            return role


@dataclass(slots=True, frozen=True)
class UpdateRoleCommand(Command):
    role_id: int
    name: str | None
    permission_ids: list[int] | None


class UpdateRoleCommandHandler(CommandHandler[UpdateRoleCommand, Role]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UpdateRoleCommand) -> Role:
        async with self._uow:
            role = await load_role(self._uow, cmd.role_id)
            permissions = None
            if cmd.permission_ids is not None:
                permissions = await load_permissions(self._uow, cmd.permission_ids)
            role.update(cmd.name, permissions)
            await self._uow.commit()
            return role


@dataclass(slots=True, frozen=True)
class DeleteRoleCommand(Command):
    role_id: int


class DeleteRoleCommandHandler(CommandHandler[DeleteRoleCommand, None]):
    """A role that somebody still has is refused by the database."""

    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteRoleCommand) -> None:
        async with self._uow:
            role = await load_role(self._uow, cmd.role_id)
            role.check_deletable()
            await self._uow.roles.delete(role)
            await self._uow.commit()

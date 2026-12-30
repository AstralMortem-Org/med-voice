from dataclasses import dataclass

from clinic.application.exceptions import InvalidToken
from clinic.application.ports import IHasher, ITokens
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from tenants.application.exceptions import OperatorUnauthorized
from tenants.application.ports import ITenantUnitOfWork
from tenants.domain.entities import Operator


@dataclass(slots=True, frozen=True)
class SaveOperatorCommand(Command):
    email: str
    password: str


class SaveOperatorCommandHandler(CommandHandler[SaveOperatorCommand, None]):
    """Adds an operator, or changes the password of an existing one."""

    def __init__(self, uow: ITenantUnitOfWork, hasher: IHasher):
        self._uow = uow
        self._hasher = hasher

    async def handle(self, cmd: SaveOperatorCommand) -> None:
        email, hashed = cmd.email.strip().lower(), await self._hasher.hash(cmd.password)
        async with self._uow:
            operator = await self._uow.operators.get_by_email(email)
            if operator is None:
                await self._uow.operators.add(Operator(email=email, hashed_password=hashed))
            else:
                operator.hashed_password = hashed
            await self._uow.commit()


@dataclass(slots=True, frozen=True)
class OperatorLoginCommand(Command):
    email: str
    password: str


class OperatorLoginCommandHandler(CommandHandler[OperatorLoginCommand, str]):
    def __init__(self, uow: ITenantUnitOfWork, hasher: IHasher, tokens: ITokens):
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens

    async def handle(self, cmd: OperatorLoginCommand) -> str:
        async with self._uow:
            operator = await self._uow.operators.get_by_email(cmd.email.strip().lower())
        is_valid, _ = await self._hasher.verify(cmd.password, operator and operator.hashed_password)
        if operator is None or not is_valid:
            raise OperatorUnauthorized(msg="Невірний email або пароль")
        return self._tokens.create(operator.operator_id)


@dataclass(slots=True, frozen=True)
class AuthenticateOperatorQuery(Query):
    token: str


class AuthenticateOperatorQueryHandler(QueryHandler[AuthenticateOperatorQuery, Operator]):
    def __init__(self, uow: ITenantUnitOfWork, tokens: ITokens):
        self._uow = uow
        self._tokens = tokens

    async def handle(self, query: AuthenticateOperatorQuery) -> Operator:
        try:
            operator_id = self._tokens.decode(query.token)
        except InvalidToken as e:
            raise OperatorUnauthorized(msg="Потрібно увійти") from e
        async with self._uow:
            operator = await self._uow.operators.get(operator_id)
        if operator is None:
            raise OperatorUnauthorized(msg="Потрібно увійти")
        return operator

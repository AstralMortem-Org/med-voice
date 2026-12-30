from dataclasses import dataclass

from clinic.application.exceptions import InvalidCredentials, InvalidToken
from clinic.application.ports import IClinicUnitOfWork, IHasher, ITokens
from clinic.domain.entities import Doctor
from shared.application.messages import Command, CommandHandler, Query, QueryHandler


@dataclass(slots=True, frozen=True)
class LoginCommand(Command):
    username: str
    password: str


class LoginCommandHandler(CommandHandler[LoginCommand, str]):
    def __init__(self, uow: IClinicUnitOfWork, hasher: IHasher, tokens: ITokens):
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens

    async def handle(self, cmd: LoginCommand) -> str:
        async with self._uow:
            doctor = await self._uow.doctors.get_by_login(cmd.username)
            is_valid, new_hash = await self._hasher.verify(cmd.password, doctor and doctor.hashed_password)
            if doctor is None or not is_valid or not doctor.is_active:
                raise InvalidCredentials()
            if new_hash is not None:
                doctor.hashed_password = new_hash
                await self._uow.commit()
            return self._tokens.create(doctor.doctor_id)


@dataclass(slots=True, frozen=True)
class AuthenticateQuery(Query):
    token: str


class AuthenticateQueryHandler(QueryHandler[AuthenticateQuery, Doctor]):
    def __init__(self, uow: IClinicUnitOfWork, tokens: ITokens):
        self._uow = uow
        self._tokens = tokens

    async def handle(self, query: AuthenticateQuery) -> Doctor:
        doctor_id = self._tokens.decode(query.token)
        async with self._uow:
            doctor = await self._uow.doctors.get_for_auth(doctor_id)
        if doctor is None or not doctor.is_active:
            raise InvalidToken()
        return doctor

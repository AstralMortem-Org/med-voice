"""Who makes the request and what they may do. Other modules may import this file."""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi.params import Depends as DependsParam
from fastapi.security import OAuth2PasswordBearer

from clinic.application.handlers.auth import AuthenticateQuery, AuthenticateQueryHandler
from clinic.domain.entities import Doctor
from clinic.presentation.providers import TokensDep, UOWDep
from shared.application.exceptions import Forbidden, Unauthorized

_bearer = OAuth2PasswordBearer("/api/v1/auth/login", auto_error=False)


async def get_current_doctor(token: Annotated[str | None, Depends(_bearer)], uow: UOWDep, tokens: TokensDep) -> Doctor:
    if token is None:
        raise Unauthorized(msg="Потрібно увійти")
    return await AuthenticateQueryHandler(uow, tokens).handle(AuthenticateQuery(token))


CurrentDoctorDep = Annotated[Doctor, Depends(get_current_doctor)]


def check_permission(doctor: Doctor, *permissions: str) -> None:
    """At least one of the permissions, written as "resource:action"."""
    if not any(doctor.can(*permission.split(":")) for permission in permissions):
        raise Forbidden({"required": permissions}, msg="Недостатньо прав")


def allow(*permissions: str) -> DependsParam:
    async def guard(doctor: CurrentDoctorDep) -> None:
        check_permission(doctor, *permissions)

    checker: Callable[..., Awaitable[None]] = guard
    return Depends(checker)

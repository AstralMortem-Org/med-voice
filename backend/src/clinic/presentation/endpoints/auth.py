from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from clinic.application.handlers.auth import LoginCommand, LoginCommandHandler
from clinic.application.handlers.doctors import (
    GetDoctorQuery,
    GetDoctorQueryHandler,
    UpdateDoctorCommand,
    UpdateDoctorCommandHandler,
)
from clinic.presentation.providers import HasherDep, TokensDep, UOWDep
from clinic.presentation.schemas import DoctorDetailRead, DoctorUpdate, LoginResponse
from clinic.presentation.security import CurrentDoctorDep
from shared.presentation.rate_limit import RateLimit

router = APIRouter(prefix="/auth", tags=["Auth"])


# The whole clinic usually has one address, so the limit is per clinic rather than per person.
@router.post("/login", response_model=LoginResponse, dependencies=[Depends(RateLimit(30, seconds=60))])
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], uow: UOWDep, hasher: HasherDep, tokens: TokensDep
):
    token = await LoginCommandHandler(uow, hasher, tokens).handle(LoginCommand(form.username, form.password))
    return LoginResponse(access_token=token)


@router.get("/me", response_model=DoctorDetailRead)
async def me(doctor: CurrentDoctorDep, uow: UOWDep):
    return await GetDoctorQueryHandler(uow).handle(GetDoctorQuery(doctor.doctor_id))


@router.patch("/me", response_model=DoctorDetailRead)
async def update_me(body: DoctorUpdate, doctor: CurrentDoctorDep, uow: UOWDep, hasher: HasherDep):
    changes = body.changes(exclude={"role_id", "department_id"})
    return await UpdateDoctorCommandHandler(uow, hasher).handle(UpdateDoctorCommand(doctor, doctor.doctor_id, changes))

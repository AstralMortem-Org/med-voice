import uuid

from fastapi import APIRouter, status

from clinic.application.handlers import departments as d
from clinic.application.handlers import doctors as h
from clinic.application.handlers import roles as r
from clinic.presentation.providers import HasherDep, PageDep, UOWDep
from clinic.presentation.schemas import (
    DepartmentCreate,
    DepartmentDetailRead,
    DepartmentRead,
    DepartmentUpdate,
    DoctorCreate,
    DoctorDetailRead,
    DoctorRead,
    DoctorUpdate,
    PermissionRead,
    RoleCreate,
    RoleRead,
    RoleUpdate,
)
from clinic.presentation.security import CurrentDoctorDep, allow
from shared.presentation.schemas import PageResponse

doctors = APIRouter(prefix="/doctors", tags=["Doctors"])
departments = APIRouter(prefix="/departments", tags=["Departments"])
roles = APIRouter(prefix="/roles", tags=["Roles"])
permissions = APIRouter(prefix="/permissions", tags=["Roles"])


@doctors.get("/", response_model=PageResponse[DoctorRead], dependencies=[allow("doctors:retrieve")])
async def list_doctors(uow: UOWDep, page: PageDep, search: str = ""):
    return await h.ListDoctorsQueryHandler(uow).handle(h.ListDoctorsQuery(search, page))


@doctors.get("/{doctor_id}", response_model=DoctorDetailRead, dependencies=[allow("doctors:retrieve")])
async def get_doctor(doctor_id: uuid.UUID, uow: UOWDep):
    return await h.GetDoctorQueryHandler(uow).handle(h.GetDoctorQuery(doctor_id))


@doctors.post("/", response_model=DoctorDetailRead, dependencies=[allow("doctors:create")])
async def create_doctor(body: DoctorCreate, actor: CurrentDoctorDep, uow: UOWDep, hasher: HasherDep):
    fields = body.model_dump(exclude={"password", "role_id"})
    command = h.CreateDoctorCommand(actor, fields, body.password, body.role_id)
    return await h.CreateDoctorCommandHandler(uow, hasher).handle(command)


@doctors.patch("/{doctor_id}", response_model=DoctorDetailRead, dependencies=[allow("doctors:update")])
async def update_doctor(
    doctor_id: uuid.UUID, body: DoctorUpdate, actor: CurrentDoctorDep, uow: UOWDep, hasher: HasherDep
):
    command = h.UpdateDoctorCommand(actor, doctor_id, body.changes())
    return await h.UpdateDoctorCommandHandler(uow, hasher).handle(command)


@doctors.delete("/{doctor_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[allow("doctors:delete")])
async def delete_doctor(doctor_id: uuid.UUID, actor: CurrentDoctorDep, uow: UOWDep) -> None:
    await h.DeleteDoctorCommandHandler(uow).handle(h.DeleteDoctorCommand(actor, doctor_id))


@departments.get("/", response_model=PageResponse[DepartmentRead], dependencies=[allow("departments:retrieve")])
async def list_departments(uow: UOWDep, page: PageDep):
    return await d.ListDepartmentsQueryHandler(uow).handle(d.ListDepartmentsQuery(page))


@departments.get("/{department_id}", response_model=DepartmentDetailRead, dependencies=[allow("departments:retrieve")])
async def get_department(department_id: int, uow: UOWDep):
    return await d.GetDepartmentQueryHandler(uow).handle(d.GetDepartmentQuery(department_id))


@departments.post("/", response_model=DepartmentRead, dependencies=[allow("departments:create")])
async def create_department(body: DepartmentCreate, uow: UOWDep):
    return await d.CreateDepartmentCommandHandler(uow).handle(d.CreateDepartmentCommand(body.model_dump()))


@departments.patch("/{department_id}", response_model=DepartmentRead, dependencies=[allow("departments:update")])
async def update_department(department_id: int, body: DepartmentUpdate, uow: UOWDep):
    command = d.UpdateDepartmentCommand(department_id, body.changes())
    return await d.UpdateDepartmentCommandHandler(uow).handle(command)


@departments.delete(
    "/{department_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[allow("departments:delete")]
)
async def delete_department(department_id: int, uow: UOWDep) -> None:
    await d.DeleteDepartmentCommandHandler(uow).handle(d.DeleteDepartmentCommand(department_id))


@permissions.get("/", response_model=PageResponse[PermissionRead], dependencies=[allow("roles:retrieve")])
async def list_permissions(uow: UOWDep, page: PageDep):
    return await r.ListPermissionsQueryHandler(uow).handle(r.ListPermissionsQuery(page))


@roles.get("/", response_model=PageResponse[RoleRead], dependencies=[allow("roles:retrieve")])
async def list_roles(uow: UOWDep, page: PageDep):
    return await r.ListRolesQueryHandler(uow).handle(r.ListRolesQuery(page))


@roles.get("/{role_id}", response_model=RoleRead, dependencies=[allow("roles:retrieve")])
async def get_role(role_id: int, uow: UOWDep):
    return await r.GetRoleQueryHandler(uow).handle(r.GetRoleQuery(role_id))


@roles.post("/", response_model=RoleRead, dependencies=[allow("roles:create")])
async def create_role(body: RoleCreate, uow: UOWDep):
    return await r.CreateRoleCommandHandler(uow).handle(r.CreateRoleCommand(body.name, body.permission_ids))


@roles.patch("/{role_id}", response_model=RoleRead, dependencies=[allow("roles:update")])
async def update_role(role_id: int, body: RoleUpdate, uow: UOWDep):
    command = r.UpdateRoleCommand(role_id, body.name, body.permission_ids)
    return await r.UpdateRoleCommandHandler(uow).handle(command)


@roles.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[allow("roles:delete")])
async def delete_role(role_id: int, uow: UOWDep) -> None:
    await r.DeleteRoleCommandHandler(uow).handle(r.DeleteRoleCommand(role_id))

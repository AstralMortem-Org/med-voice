import uuid

import pytest

from clinic.application.exceptions import InvalidCredentials, InvalidToken, ItemNotFound, UnknownPermission
from clinic.application.handlers.auth import (
    AuthenticateQuery,
    AuthenticateQueryHandler,
    LoginCommand,
    LoginCommandHandler,
)
from clinic.application.handlers.doctors import (
    CreateDoctorCommand,
    CreateDoctorCommandHandler,
    DeleteDoctorCommand,
    DeleteDoctorCommandHandler,
    UpdateDoctorCommand,
    UpdateDoctorCommandHandler,
)
from clinic.application.handlers.patients import CreatePatientCommand, CreatePatientCommandHandler
from clinic.application.handlers.roles import (
    CreateRoleCommand,
    CreateRoleCommandHandler,
    DeleteRoleCommand,
    DeleteRoleCommandHandler,
    UpdateRoleCommand,
    UpdateRoleCommandHandler,
)
from clinic.domain.entities import ADMIN_ROLE_ID, DOCTOR_ROLE_ID, Permission
from clinic.domain.exceptions import BuiltinRoleLocked, DoctorForbidden
from tests.fakes import FakeHasher, FakeTokens, make_doctor, make_role, person


class TestLogin:
    @pytest.mark.parametrize("username", ["ivan@example.com", "0501"])
    async def test_email_or_phone_returns_token(self, uow, username):
        doctor = make_doctor()
        uow.doctors.seed(doctor)
        token = await LoginCommandHandler(uow, FakeHasher(), FakeTokens()).handle(LoginCommand(username, "secret"))
        assert token == f"token:{doctor.doctor_id}"
        assert uow.commits == 0

    async def test_outdated_hash_is_replaced(self, uow):
        doctor = make_doctor(password="old:secret")
        uow.doctors.seed(doctor)
        await LoginCommandHandler(uow, FakeHasher(), FakeTokens()).handle(LoginCommand("0501", "secret"))
        assert doctor.hashed_password == "hashed:secret"
        assert uow.commits == 1

    async def test_wrong_password_and_inactive_account_fail_alike(self, uow):
        uow.doctors.seed(make_doctor(phone_number="1"), make_doctor(phone_number="2", is_active=False))
        handler = LoginCommandHandler(uow, FakeHasher(), FakeTokens())
        for command in (LoginCommand("1", "wrong"), LoginCommand("2", "secret")):
            with pytest.raises(InvalidCredentials):
                await handler.handle(command)

    async def test_unknown_user_costs_a_real_check(self, uow):
        hasher = FakeHasher()
        with pytest.raises(InvalidCredentials):
            await LoginCommandHandler(uow, hasher, FakeTokens()).handle(LoginCommand("nobody", "x"))
        assert hasher.verified == [None]


async def test_authenticate_refuses_bad_token_and_inactive_or_deleted_doctor(uow):
    inactive = make_doctor(is_active=False)
    uow.doctors.seed(inactive)
    for token in ("junk", f"token:{inactive.doctor_id}", f"token:{uuid.uuid4()}"):
        with pytest.raises(InvalidToken):
            await AuthenticateQueryHandler(uow, FakeTokens()).handle(AuthenticateQuery(token))


class TestDoctors:
    @pytest.mark.parametrize("permissions,role_id", [([], DOCTOR_ROLE_ID), (["roles:update"], ADMIN_ROLE_ID)])
    async def test_only_role_managers_choose_role(self, uow, permissions, role_id):
        command = CreateDoctorCommand(make_doctor(*permissions), person(specialization="s"), "p", ADMIN_ROLE_ID)
        doctor = await CreateDoctorCommandHandler(uow, FakeHasher()).handle(command)
        assert (doctor.role_id, doctor.hashed_password, uow.commits) == (role_id, "hashed:p", 1)

    async def test_doctor_cannot_escalate(self, uow):
        actor, other = make_doctor("doctors:update"), make_doctor()
        uow.doctors.seed(actor, other)
        handler = UpdateDoctorCommandHandler(uow, FakeHasher())
        for doctor_id, changes in [(actor.doctor_id, {"role_id": 1}), (other.doctor_id, {"password": "x"})]:
            with pytest.raises(DoctorForbidden):
                await handler.handle(UpdateDoctorCommand(actor, doctor_id, changes))
        assert uow.commits == 0
        await handler.handle(UpdateDoctorCommand(actor, actor.doctor_id, {"password": "x"}))
        assert actor.hashed_password == "hashed:x"

    async def test_only_role_managers_delete_role_managers(self, uow):
        head, admin = make_doctor("doctors:delete"), make_doctor("roles:update")
        uow.doctors.seed(admin)
        handler = DeleteDoctorCommandHandler(uow)
        with pytest.raises(DoctorForbidden):
            await handler.handle(DeleteDoctorCommand(head, admin.doctor_id))
        assert uow.commits == 0
        await handler.handle(DeleteDoctorCommand(admin, admin.doctor_id))
        with pytest.raises(ItemNotFound):
            await handler.handle(DeleteDoctorCommand(admin, admin.doctor_id))


class TestRoles:
    @pytest.fixture(autouse=True)
    def catalogue(self, uow):
        self.read = Permission(permission_id=1, resource="patients", action="retrieve")
        uow.permissions.seed(self.read)

    async def test_admin_combines_existing_permissions(self, uow):
        role = await CreateRoleCommandHandler(uow).handle(CreateRoleCommand("Registrar", [1]))
        assert role.permissions == [self.read]
        assert role.allows("patients", "retrieve") and not role.allows("patients", "delete")
        with pytest.raises(UnknownPermission):
            await CreateRoleCommandHandler(uow).handle(CreateRoleCommand("Other", [1, 999]))
        assert uow.commits == 1

    async def test_update_changes_only_what_was_sent(self, uow):
        role = make_role("patients:delete")
        uow.roles.seed(role)
        await UpdateRoleCommandHandler(uow).handle(UpdateRoleCommand(role.role_id, "New", None))
        assert role.name == "New" and role.allows("patients", "delete")
        await UpdateRoleCommandHandler(uow).handle(UpdateRoleCommand(role.role_id, None, []))
        assert role.name == "New" and role.permissions == []

    async def test_admin_role_is_locked(self, uow):
        uow.roles.seed(make_role(role_id=ADMIN_ROLE_ID), make_role(role_id=DOCTOR_ROLE_ID))
        with pytest.raises(BuiltinRoleLocked):
            await UpdateRoleCommandHandler(uow).handle(UpdateRoleCommand(ADMIN_ROLE_ID, None, []))
        for role_id in (ADMIN_ROLE_ID, DOCTOR_ROLE_ID):
            with pytest.raises(BuiltinRoleLocked):
                await DeleteRoleCommandHandler(uow).handle(DeleteRoleCommand(role_id))
        assert uow.commits == 0


async def test_empty_patient_email_is_no_email(uow):
    patient = await CreatePatientCommandHandler(uow).handle(CreatePatientCommand(person(email="", address="a")))
    assert patient.email is None

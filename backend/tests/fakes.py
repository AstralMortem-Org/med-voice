"""In-memory ports. Handlers are tested against these, SQL against a real database in tests/test_saas.py."""

import uuid
from datetime import date

from clinic.application.exceptions import InvalidToken
from clinic.application.ports import IClinicUnitOfWork, IHasher, ITokens
from clinic.domain.entities import DOCTOR_ROLE_ID, Doctor, Permission, Role
from clinic.domain.enums import Gender
from speech.application.ports import ISpeechEngine
from tenants.application.ports import ITenantUnitOfWork


class FakeRepository:
    def __init__(self, key: str):
        self._key = key
        self.rows: dict = {}

    async def get(self, id):
        return self.rows.get(id)

    async def add(self, entity):
        if getattr(entity, self._key) is None:
            setattr(entity, self._key, len(self.rows) + 100)
        self.rows[getattr(entity, self._key)] = entity

    async def delete(self, entity):
        del self.rows[getattr(entity, self._key)]

    get_for_auth = get

    async def get_by_login(self, login):
        return next((d for d in self.rows.values() if login in (d.email, d.phone_number)), None)

    async def get_many(self, ids):
        return [self.rows[id] for id in ids if id in self.rows]

    async def get_by_email(self, email):
        return next((o for o in self.rows.values() if o.email == email), None)

    async def get_by_slug(self, slug):
        return next((t for t in self.rows.values() if t.slug == slug), None)

    def seed(self, *entities):
        self.rows |= {getattr(entity, self._key): entity for entity in entities}


class FakeUoW:
    def __init__(self):
        self.commits = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def commit(self):
        self.commits += 1


class FakeClinicUoW(FakeUoW, IClinicUnitOfWork):
    departments = roles = permissions = doctors = patients = records = transcriptions = None

    def __init__(self):
        super().__init__()
        self.doctors = FakeRepository("doctor_id")
        self.roles = FakeRepository("role_id")
        self.permissions = FakeRepository("permission_id")
        self.patients = FakeRepository("patient_id")


class FakeTenantUoW(FakeUoW, ITenantUnitOfWork):
    tenants = operators = None

    def __init__(self):
        super().__init__()
        self.tenants = FakeRepository("tenant_id")
        self.doctors = []
        self.opened = None
        self.operators = FakeRepository("operator_id")

    async def provision(self, tenant, *, adopt_public=False):
        await self.tenants.add(tenant)

    async def open_clinic(self, tenant):
        self.opened = tenant

    async def add_doctor(self, doctor):
        self.doctors.append(doctor)


class FakeHasher(IHasher):
    def __init__(self):
        self.verified = []

    async def hash(self, password):
        return f"hashed:{password}"

    async def verify(self, password, hashed):
        self.verified.append(hashed)
        return hashed in (f"hashed:{password}", f"old:{password}"), (
            f"hashed:{password}" if hashed == f"old:{password}" else None
        )


class FakeTokens(ITokens):
    def create(self, doctor_id):
        return f"token:{doctor_id}"

    def decode(self, token):
        if not token.startswith("token:"):
            raise InvalidToken()
        return uuid.UUID(token.removeprefix("token:"))


class FakeEngine(ISpeechEngine):
    def __init__(self):
        self.prepared = []
        self.busy = None

    def offers(self, name):
        return name in ("small", "cloud")

    def pending(self, tenant_id):
        return self.busy

    def error(self, tenant_id):
        return None

    async def models(self):
        return []

    def prepare(self, tenant_id, name, on_ready):
        self.prepared.append((tenant_id, name, on_ready))


def person(**fields) -> dict:
    return {
        "first_name": "Іван",
        "last_name": "Іваненко",
        "middle_name": "",
        "email": "ivan@example.com",
        "phone_number": "0501",
        "birth_data": date(1990, 1, 1),
        "gender": Gender.MALE,
        **fields,
    }


def make_role(*permissions: str, role_id: int = 50) -> Role:
    pairs = [permission.split(":") for permission in permissions]
    return Role(role_id=role_id, name="test", permissions=[Permission(resource=r, action=a) for r, a in pairs])


def make_doctor(*permissions: str, password: str = "hashed:secret", **fields) -> Doctor:
    doctor = Doctor(**person(specialization="s", hashed_password=password, role_id=DOCTOR_ROLE_ID, **fields))
    doctor.role = make_role(*permissions)
    doctor.department = None
    doctor.patients = []
    return doctor

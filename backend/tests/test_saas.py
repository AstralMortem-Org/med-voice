"""The whole server with a real database. Set TEST_DATABASE_URL to an EMPTY PostgreSQL 17 database: it is erased."""

import asyncio
import os

import httpx
import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

import cli
from clinic.infrastructure.hasher import PwdlibHasher
from clinic.infrastructure.media import EncryptedMediaStorage
from main import app
from shared.infrastructure.config import get_config
from shared.infrastructure.db import get_engine, mapper_registry
from shared.infrastructure.migrate import upgrade
from shared.presentation.rate_limit import RateLimit
from tenants.application.operators import SaveOperatorCommand, SaveOperatorCommandHandler
from tenants.infrastructure.uow import SATenantUnitOfWork

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")

PASSWORD = "correct horse"
CLINICS = "/api/v1/platform/clinics/"


async def erase(engine):
    async with engine.begin() as c:
        for schema in await c.scalars(
            text(
                "SELECT nspname FROM pg_namespace WHERE nspname LIKE 'tenant\\_%' OR nspname IN ('platform', 'public')"
            )
        ):
            await c.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        await c.execute(text("CREATE SCHEMA public"))


@pytest.fixture
async def db(monkeypatch, tmp_path):
    config = get_config()
    monkeypatch.setattr(config, "DATABASE_URL", URL)
    monkeypatch.setattr(config, "DEBUG", False)
    monkeypatch.setattr(config, "BASE_DOMAIN", "med-voice.test")
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(RateLimit, "__call__", _no_limit)
    engine = create_async_engine(URL, poolclass=NullPool)
    await erase(engine)
    get_engine.cache_clear()
    yield engine
    await get_engine().dispose()
    get_engine.cache_clear()


async def _no_limit(self, request):
    pass


@pytest.fixture
async def platform(db):
    await cli._migrate()
    return db


def at(host: str, token: str = "") -> httpx.AsyncClient:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=f"http://{host}", headers=headers)


def registration(slug: str) -> dict:
    admin = {
        "first_name": "Ада", "last_name": slug, "email": "admin@example.com", "phone_number": "0501",
        "birth_data": "1990-01-01", "gender": "female", "password": PASSWORD,
    }  # fmt: skip
    return {"slug": slug, "name": slug.title(), "admin": admin}


async def operator() -> httpx.AsyncClient:
    uow = SATenantUnitOfWork(get_engine())
    await SaveOperatorCommandHandler(uow, PwdlibHasher()).handle(SaveOperatorCommand("Boss@example.com", PASSWORD))
    async with at("admin.med-voice.test") as panel:
        form = {"username": "boss@example.com", "password": PASSWORD}
        response = await panel.post("/api/v1/platform/login", data=form)
        assert response.status_code == 200, response.text
    return at("admin.med-voice.test", response.json()["access_token"])


async def register(slug: str) -> httpx.AsyncClient:
    async with await operator() as panel:
        response = await panel.post(CLINICS, json=registration(slug))
        assert response.status_code == 201, response.text
    return await login(slug, "admin@example.com")


async def login(slug: str, username: str) -> httpx.AsyncClient:
    host = f"{slug}.med-voice.test"
    async with at(host) as anonymous:
        response = await anonymous.post("/api/v1/auth/login", data={"username": username, "password": PASSWORD})
        assert response.status_code == 200, response.text
    return at(host, response.json()["access_token"])


async def create(client: httpx.AsyncClient, resource: str, **body) -> dict:
    response = await client.post(f"/api/v1/{resource}/", json=body)
    assert response.status_code == 200, response.text
    return response.json()


PATIENT = {
    "first_name": "Іван", "last_name": "Іваненко", "middle_name": "І", "phone_number": "0671",
    "address": "Київ", "birth_data": "1980-02-03", "gender": "male",
}  # fmt: skip


async def test_clinics_are_isolated(platform):
    alpha, beta = await register("alpha"), await register("be-ta")

    # The same people may exist in both clinics.
    patient = await create(alpha, "patients", **PATIENT)
    await create(beta, "patients", **PATIENT)
    assert (await alpha.post("/api/v1/patients/", json=PATIENT)).status_code == 409
    assert (await beta.get(f"/api/v1/patients/{patient['patient_id']}")).status_code == 404
    assert (await alpha.get(f"/api/v1/patients/{patient['patient_id']}")).status_code == 200

    # Many requests share the pooled connections, and each one stays in its clinic.
    await alpha.patch(f"/api/v1/patients/{patient['patient_id']}", json={"last_name": "Alpha"})
    answers = await asyncio.gather(*(c.get("/api/v1/patients/") for c in [alpha, beta] * 20))
    assert [a.json()["items"][0]["last_name"] for a in answers] == ["Alpha", "Іваненко"] * 20

    # A token works only in its own clinic.
    async with at("be-ta.med-voice.test", alpha.headers["Authorization"].split()[1]) as stranger:
        assert (await stranger.get("/api/v1/auth/me")).status_code == 401

    # So do recordings, although their addresses are equal.
    params = {"file_path": "records", "file_name": "a.wav"}
    await alpha.post("/api/v1/files/upload", params=params, files={"file": b"alpha"})
    assert (await alpha.get("/media/records/a.wav")).content == b"alpha"
    assert (await beta.get("/media/records/a.wav")).status_code == 404


async def test_taken_or_failed_registration_leaves_nothing_behind(platform, monkeypatch):
    await register("alpha")
    async with await operator() as panel, at("med-voice.test") as site:
        assert (await site.post("/api/v1/tenants/", json=registration("alpha"))).status_code in (404, 405)
        assert (await panel.post(CLINICS, json=registration("alpha"))).status_code == 409
        broken = registration("broken")
        broken["admin"]["phone_number"] = "\x00"  # passes validation, PostgreSQL refuses it
        assert (await panel.post(CLINICS, json=broken)).status_code == 400
        assert (await panel.post(CLINICS, json=registration("www"))).status_code == 422
        for domain, status in {
            "med-voice.test": 204,
            "admin.med-voice.test": 204,
            "alpha.med-voice.test": 204,
            "broken.med-voice.test": 404,
            "evil.com": 404,
        }.items():  # fmt: skip
            response = await site.get("/api/v1/tenants/certificate", params={"domain": domain})
            assert response.status_code == status, domain
        assert (await site.get("/api/v1/tenants/current")).status_code == 404
        assert (await site.get("/api/v1/patients/")).status_code == 404
    async with platform.connect() as c:
        assert not await c.scalar(text("SELECT 1 FROM pg_namespace WHERE nspname = 'tenant_broken'"))
    await register("broken")  # the address is still free


async def test_operator_controls_clinics(platform):
    alpha = await register("alpha")
    await register("beta")
    await create(alpha, "patients", **PATIENT)
    async with await operator() as panel:
        clinics = {c["slug"]: c for c in (await panel.get(CLINICS)).json()}
        assert clinics["alpha"]["statistics"]["patients"] == 1
        assert clinics["beta"]["statistics"] == {
            "doctors": 1, "patients": 0, "records": 0, "audio_seconds": 0, "last_record_at": None,
        }  # fmt: skip
        url = f"{CLINICS}{clinics['alpha']['tenant_id']}"

        # The only administrator lost the password.
        second = registration("alpha")["admin"] | {"email": "second@example.com", "phone_number": "2"}
        assert (await panel.post(f"{url}/admins", json=second)).status_code == 204
        assert (await panel.post(f"{url}/admins", json=second)).status_code == 409
        me = (await (await login("alpha", "second@example.com")).get("/api/v1/auth/me")).json()
        assert me["role"]["name"] == "ADMIN"
        assert len((await (await login("beta", "admin@example.com")).get("/api/v1/doctors/")).json()["items"]) == 1

        # A suspended clinic is closed for everybody, also with a valid token, and loses nothing.
        assert (await panel.patch(url, json={"name": "Renamed", "is_active": False})).json()["name"] == "Renamed"
        assert (await alpha.get("/api/v1/patients/")).status_code == 403
        assert (await panel.patch(url, json={"is_active": True})).status_code == 200
        assert (await alpha.get("/api/v1/patients/")).json()["total"] == 1


async def test_panel_is_only_for_operators_on_its_own_domain(platform):
    admin = await register("alpha")
    panel = await operator()
    token = panel.headers["Authorization"].split()[1]
    clinic_token = admin.headers["Authorization"].split()[1]
    for host, header, status in [
        ("admin.med-voice.test", "", 401),
        ("admin.med-voice.test", clinic_token, 401),
        ("alpha.med-voice.test", token, 404),
        ("med-voice.test", token, 404),
    ]:
        async with at(host, header) as client:
            for path in ("clinics/", "usage"):
                assert (await client.get(f"/api/v1/platform/{path}")).status_code == status, (host, path)
    async with at("alpha.med-voice.test", token) as client:  # an operator is not a user of any clinic
        assert (await client.get("/api/v1/patients/")).status_code == 401
    form = {"username": "boss@example.com", "password": "wrong"}
    assert (await panel.post("/api/v1/platform/login", data=form)).status_code == 401


async def test_simultaneous_registrations(platform):
    await operator()
    clinics = await asyncio.gather(*(register(f"clinic{i}") for i in range(4)))
    names = [(await clinic.get("/api/v1/auth/me")).json()["last_name"] for clinic in clinics]
    assert names == [f"clinic{i}" for i in range(4)]


async def test_roles(platform):
    admin = await register("alpha")
    roles = {r["name"]: r for r in (await admin.get("/api/v1/roles/")).json()["items"]}
    assert set(roles) == {"ADMIN", "DIRECTOR", "DEPARTMENT_HEAD", "HEAD", "DOCTOR", "INTERN"}
    allowed = {name: {f"{p['resource']}:{p['action']}" for p in r["permissions"]} for name, r in roles.items()}
    assert (roles["ADMIN"]["role_id"], roles["DOCTOR"]["role_id"]) == (1, 3)
    assert "roles:update" in allowed["ADMIN"] and "models:update" in allowed["ADMIN"]
    assert allowed["ADMIN"] - allowed["DIRECTOR"] == {"roles:create", "roles:update", "roles:delete", "models:update"}
    assert allowed["DEPARTMENT_HEAD"] - allowed["HEAD"] == {
        "departments:create", "departments:update", "departments:delete", "doctors:delete",
    }  # fmt: skip

    permissions = (await admin.get("/api/v1/permissions/", params={"size": 100})).json()["items"]
    ids = [p["permission_id"] for p in permissions if p["resource"] == "patients" and p["action"] == "retrieve"]
    role = await create(admin, "roles", name="Registrar", permission_ids=ids)
    registrar = {**PATIENT, "email": "r@example.com", "specialization": "s", "password": PASSWORD}
    del registrar["address"]
    doctor = await create(admin, "doctors", **registrar, role_id=role["role_id"])
    assert doctor["role"]["name"] == "Registrar"

    client = await login("alpha", "r@example.com")
    assert (await client.get("/api/v1/patients/")).status_code == 200
    assert (await client.get("/api/v1/doctors/")).status_code == 403
    assert (await client.post("/api/v1/patients/", json=PATIENT)).status_code == 403

    assert (await admin.delete(f"/api/v1/roles/{role['role_id']}")).status_code == 409  # somebody has it
    assert (await admin.patch("/api/v1/roles/1", json={"permission_ids": []})).status_code == 403
    changed = await admin.patch(f"/api/v1/roles/{role['role_id']}", json={"permission_ids": []})
    assert changed.json()["permissions"] == []
    assert (await client.get("/api/v1/patients/")).status_code == 403


async def test_medical_records(platform):
    admin = await register("alpha")
    me = (await admin.get("/api/v1/auth/me")).json()
    patient = await create(admin, "patients", **PATIENT)
    department = await create(admin, "departments", name="Хірургія")
    updated = await admin.patch(
        f"/api/v1/doctors/{me['doctor_id']}", json={"department_id": department["department_id"]}
    )
    assert updated.json()["department"]["name"] == "Хірургія"

    body = {"patient_id": patient["patient_id"], "doctor_id": me["doctor_id"], "department_id": 1}
    record = await create(admin, "med-records", **body, examination_date="2026-12-29T10:00:00")
    assert (record["patient"]["last_name"], record["department"]["name"]) == ("Іваненко", "Хірургія")
    url = f"/api/v1/med-records/{record['record_id']}"
    body = {"audio_url": "/media/a.wav", "transcription_text": "Болить"}
    transcription = (await admin.post(f"{url}/transcriptions", json=body)).json()
    assert (await admin.get(url)).json()["transcriptions"][0]["transcription_text"] == "Болить"
    one = await admin.get(f"{url}/transcriptions/{transcription['transcription_id']}")
    assert one.json()["asr_model"] == "whisper"
    assert (await admin.get(f"{url}/transcriptions")).json()["total"] == 1

    async def total(**params):
        return (await admin.get("/api/v1/med-records/", params=params)).json()["total"]

    assert await total(examination_date__gte="2026-12-29T00:00:00", examination_date__lt="2026-12-30T00:00:00") == 1
    assert await total(examination_date__gte="2026-12-30T00:00:00") == 0
    assert await total(doctor_id=me["doctor_id"], patient_id=patient["patient_id"], department_id=1) == 1

    # "Last First" finds the person, "%" is not a wildcard.
    found = [
        (await admin.get("/api/v1/patients/", params={"search": s})).json()["total"] for s in ("іваненко Іван", "%")
    ]
    assert found == [1, 0]
    details = (await admin.get(f"/api/v1/doctors/{me['doctor_id']}")).json()
    assert [p["patient_id"] for p in details["patients"]] == [patient["patient_id"]]
    assert len((await admin.get("/api/v1/departments/1")).json()["doctors"]) == 1

    # Nothing with medical data disappears by accident.
    for path in (url, f"/api/v1/doctors/{me['doctor_id']}", f"/api/v1/patients/{patient['patient_id']}"):
        assert (await admin.delete(path)).status_code == 409, path
    assert (await admin.patch(url, json={"examination_date": "2026-12-30T10:00:00"})).status_code == 200
    assert (await admin.delete(f"{url}/transcriptions/{transcription['transcription_id']}")).status_code == 204
    assert (await admin.delete(url)).status_code == 204
    assert (await admin.delete("/api/v1/departments/1")).status_code == 204
    assert (await admin.get("/api/v1/auth/me")).json()["department"] is None

    too_long = await admin.patch(f"/api/v1/patients/{patient['patient_id']}", json={"phone_number": "1" * 50})
    assert too_long.status_code == 400


async def test_single_clinic_becomes_a_tenant(db, tmp_path):
    from typer.testing import CliRunner

    # The state of an installation before the SaaS version.
    async with db.begin() as c:
        await c.run_sync(lambda sync: upgrade(sync, "clinic", "public", "b3d5a1c7e204"))
        await c.execute(
            text(
                "INSERT INTO patients VALUES (gen_random_uuid(), NULL, 'a', 'f', 'Old', 'm', '1', now(), 'MALE', true)"
            )
        )
    (tmp_path / "media" / "records").mkdir(parents=True)
    (tmp_path / "media" / "records" / "a.wav").write_bytes(b"old")
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "active").write_text("small")
    await cli._migrate()

    async def adopt(slug):
        return await asyncio.to_thread(CliRunner().invoke, cli.app, ["adopt-clinic", slug, "Стара клініка"])

    result = await adopt("old")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "media" / "tenant_old" / "records" / "a.wav").read_bytes()[-19:] != b"old"
    storage = EncryptedMediaStorage(tmp_path / "media" / "tenant_old", get_config().DATA_ENCRYPTION_KEY)
    assert b"".join(storage.open("records/a.wav")) == b"old"
    assert [p.name for p in (tmp_path / "media" / "tenant_old" / "records").iterdir()] == ["a.wav"]
    async with db.connect() as c:
        assert await c.scalar(text("SELECT last_name FROM tenant_old.patients")) == "Old"
        assert await c.scalar(text("SELECT asr_model FROM platform.tenants")) == "small"
        assert await c.scalar(text("SELECT count(*) FROM tenant_old.roles")) == 6
    assert (await adopt("again")).exit_code == 1
    await cli._migrate()  # running it again is safe


async def test_migrations_match_the_tables(platform):
    await register("alpha")

    def difference(connection):
        connection.execute(text("SET search_path TO tenant_alpha"))
        connection.dialect.default_schema_name = "tenant_alpha"
        options = {
            "include_object": lambda o, name, kind, *_: getattr(o, "schema", None) is None and name != "alembic_version"
        }
        return compare_metadata(MigrationContext.configure(connection, opts=options), mapper_registry.metadata)

    async with platform.connect() as c:
        assert await c.run_sync(difference) == []

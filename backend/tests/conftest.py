import os

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

# Before the app reads its settings.
os.environ |= {"DATA_ENCRYPTION_KEY": "0" * 32, "LANGFUSE_URL": "", "BASE_DOMAIN": "localhost"}

from clinic.presentation.providers import get_hasher, get_storage, get_tokens, get_uow  # noqa: E402
from clinic.presentation.security import get_current_doctor  # noqa: E402
from main import app  # noqa: E402
from tenants.domain.entities import Tenant  # noqa: E402
from tenants.presentation.security import get_tenant  # noqa: E402
from tests import fakes  # noqa: E402


@pytest.fixture
def uow():
    return fakes.FakeClinicUoW()


@pytest.fixture
def tenant():
    return Tenant(slug="alpha", name="Alpha", asr_model="small")


@pytest.fixture
def client(uow, tenant, tmp_path):
    """The whole app without a database; `client.login(...)` chooses the permissions."""
    from clinic.infrastructure.media import EncryptedMediaStorage

    app.dependency_overrides |= {
        get_uow: lambda: uow,
        get_tenant: lambda: tenant,
        get_tokens: lambda: fakes.FakeTokens(),
        get_hasher: lambda: fakes.FakeHasher(),
        get_storage: lambda: EncryptedMediaStorage(tmp_path / tenant.schema, SecretStr("k" * 32)),
    }
    client = TestClient(app)

    def login(*permissions):
        doctor = fakes.make_doctor(*permissions)
        app.dependency_overrides[get_current_doctor] = lambda: doctor
        return doctor

    client.login = login
    yield client
    app.dependency_overrides.clear()

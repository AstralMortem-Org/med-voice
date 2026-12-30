import pytest

from clinic.domain.entities import ADMIN_ROLE_ID
from shared.domain.exceptions import ValidationError
from tenants.application.exceptions import TenantNotFound
from tenants.application.handlers import (
    RegisterTenantCommand,
    RegisterTenantCommandHandler,
    ResolveTenantQuery,
    ResolveTenantQueryHandler,
)
from tenants.domain.entities import TenantSlug
from tests.fakes import FakeHasher, FakeTenantUoW, person


@pytest.mark.parametrize(
    "slug", ["", "ab", "-abc", "abc-", "Abc", "a.b.c", "клініка", 'a"; DROP', "www", "api", "a" * 41, "abc\n"]
)
def test_bad_slug_is_refused(slug):
    with pytest.raises(ValidationError):
        TenantSlug(slug)


async def test_registration_creates_clinic_with_administrator():
    uow = FakeTenantUoW()
    command = RegisterTenantCommand(TenantSlug("my-clinic"), "My clinic", person(specialization="s"), "secret")
    tenant = await RegisterTenantCommandHandler(uow, FakeHasher()).handle(command)
    assert tenant.schema == "tenant_my-clinic"
    assert [(d.role_id, d.hashed_password) for d in uow.doctors] == [(ADMIN_ROLE_ID, "hashed:secret")]
    assert uow.commits == 1


async def test_host_chooses_the_clinic(tenant):
    uow = FakeTenantUoW()
    uow.tenants.seed(tenant)
    handler = ResolveTenantQueryHandler(uow, "med-voice.com")
    assert await handler.handle(ResolveTenantQuery("Alpha.med-voice.com")) is tenant
    for host in ("beta.med-voice.com", "med-voice.com", "alpha", "alpha.evil.com", "x.alpha.med-voice.com", ""):
        with pytest.raises(TenantNotFound):
            await handler.handle(ResolveTenantQuery(host))

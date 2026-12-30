import uuid
from datetime import date, datetime

from pydantic import EmailStr, Field

from clinic.domain.enums import Gender
from shared.presentation.schemas import Schema
from tenants.application.handlers import RegisterTenantCommand
from tenants.domain.entities import TenantSlug


class TenantRead(Schema):
    slug: str
    name: str


class TenantDetailRead(TenantRead):
    tenant_id: uuid.UUID
    asr_model: str | None
    is_active: bool


class StatisticsRead(Schema):
    doctors: int
    patients: int
    records: int
    audio_seconds: int
    last_record_at: datetime | None


class ClinicRead(TenantDetailRead):
    statistics: StatisticsRead


class ClinicUpdate(Schema):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    is_active: bool | None = None


class TenantAdmin(Schema):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    middle_name: str = Field(default="", max_length=100)
    email: EmailStr = Field(max_length=150)
    phone_number: str = Field(min_length=1, max_length=15)
    birth_data: date
    gender: Gender
    password: str = Field(min_length=8, max_length=128)

    def to_person(self) -> dict:
        return self.model_dump(exclude={"password"}) | {"specialization": "Адміністратор"}


class TenantRegister(Schema):
    slug: str
    name: str = Field(min_length=1, max_length=200)
    admin: TenantAdmin

    def to_dto(self) -> RegisterTenantCommand:
        return RegisterTenantCommand(
            slug=TenantSlug(self.slug.strip().lower()),
            name=self.name,
            admin=self.admin.to_person(),
            password=self.admin.password,
        )

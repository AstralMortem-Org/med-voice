"""Relationships are init=False: they come from the database, new entities are linked by ids."""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from clinic.domain.enums import Gender
from clinic.domain.exceptions import BuiltinRoleLocked, DoctorForbidden

# The first rows of every clinic's roles table, see the RBAC migration.
ADMIN_ROLE_ID = 1
DOCTOR_ROLE_ID = 3


class Entity:
    created_at: datetime
    updated_at: datetime

    def change(self, changes: dict[str, Any]) -> None:
        for name, value in changes.items():
            setattr(self, name, value)


@dataclass(eq=False, kw_only=True)
class Permission(Entity):
    """Something the program can allow; clinics combine permissions into roles but do not invent them."""

    permission_id: int | None = None
    resource: str
    action: str


@dataclass(eq=False, kw_only=True)
class Role(Entity):
    role_id: int | None = None
    name: str
    permissions: list[Permission] = field(default_factory=list)

    def allows(self, resource: str, action: str) -> bool:
        return any(p.resource == resource and p.action == action for p in self.permissions)

    def update(self, name: str | None, permissions: list[Permission] | None) -> None:
        # Without its administrators a clinic could never restore its settings.
        if self.role_id == ADMIN_ROLE_ID:
            raise BuiltinRoleLocked(msg="Роль адміністратора не можна змінювати")
        if name is not None:
            self.name = name
        if permissions is not None:
            self.permissions = permissions

    def check_deletable(self) -> None:
        if self.role_id in (ADMIN_ROLE_ID, DOCTOR_ROLE_ID):
            raise BuiltinRoleLocked(msg="Цю вбудовану роль не можна видалити")


@dataclass(eq=False, kw_only=True)
class Department(Entity):
    department_id: int | None = None
    name: str
    description: str | None = None
    contact_phone: str | None = None
    doctors: list["Doctor"] = field(init=False, repr=False)


@dataclass(eq=False, kw_only=True)
class Person(Entity):
    first_name: str
    last_name: str
    middle_name: str
    phone_number: str
    birth_data: date
    gender: Gender
    is_active: bool = True


@dataclass(eq=False, kw_only=True)
class Doctor(Person):
    """Any employee with a login: the role decides what they may do."""

    doctor_id: uuid.UUID = field(default_factory=uuid.uuid4)
    email: str
    hashed_password: str = field(repr=False)
    specialization: str
    department_id: int | None = None
    role_id: int = DOCTOR_ROLE_ID
    role: Role = field(init=False, repr=False)
    department: Department | None = field(init=False, repr=False)
    patients: list["Patient"] = field(init=False, repr=False)

    def can(self, resource: str, action: str) -> bool:
        return self.role.allows(resource, action)

    @property
    def manages_roles(self) -> bool:
        return self.can("roles", "update")

    def check_may_edit(self, doctor_id: uuid.UUID, changes: dict[str, Any]) -> None:
        # Otherwise anyone who may edit doctors could make themselves an admin or take over another account.
        if self.manages_roles:
            return
        if "role_id" in changes or ("password" in changes and doctor_id != self.doctor_id):
            raise DoctorForbidden(msg="Лише адміністратор може змінювати ролі та чужі паролі")

    def check_may_delete(self, doctor: "Doctor") -> None:
        if doctor.manages_roles and not self.manages_roles:
            raise DoctorForbidden(msg="Лише адміністратор може видалити адміністратора")


@dataclass(eq=False, kw_only=True)
class Patient(Person):
    patient_id: uuid.UUID = field(default_factory=uuid.uuid4)
    email: str | None = None
    address: str


@dataclass(eq=False, kw_only=True)
class Transcription(Entity):
    transcription_id: int | None = None
    record_id: uuid.UUID
    audio_url: str
    audio_duration: int = 0
    transcription_text: str
    is_processed: bool = False
    asr_model: str = "whisper"
    asr_config: dict = field(default_factory=dict)
    language: str = "uk"


@dataclass(eq=False, kw_only=True)
class MedicalRecord(Entity):
    record_id: uuid.UUID = field(default_factory=uuid.uuid4)
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    department_id: int
    examination_date: datetime
    patient: Patient = field(init=False, repr=False)
    doctor: Doctor = field(init=False, repr=False)
    department: Department = field(init=False, repr=False)
    transcriptions: list[Transcription] = field(init=False, repr=False)

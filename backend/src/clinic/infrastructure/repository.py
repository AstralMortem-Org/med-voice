import uuid
from collections.abc import Collection

from sqlalchemy import Select, Table, or_, select
from sqlalchemy.orm import raiseload, selectinload
from sqlalchemy.orm.attributes import set_committed_value

from clinic.domain.entities import Department, Doctor, MedicalRecord, Patient, Permission, Role, Transcription
from clinic.domain.repository import (
    IDepartmentRepository,
    IDoctorRepository,
    IPatientRepository,
    IPermissionRepository,
    IRecordRepository,
    IRoleRepository,
    ITranscriptionRepository,
    RecordFilter,
)
from clinic.infrastructure import orm
from shared.domain.pagination import Page, PageParams
from shared.infrastructure.db import SARepository


def match_words(stmt: Select, table: Table, columns: list[str], text: str) -> Select:
    """Every word must match some column, so "Last First" finds the person."""
    for word in text.split():
        stmt = stmt.where(or_(*(table.c[column].icontains(word, autoescape=True) for column in columns)))
    return stmt


class SADepartmentRepository(SARepository[Department, int], IDepartmentRepository):
    entity = Department
    # Also needed by delete(): the doctors stay, without a department.
    options = (selectinload(Department.doctors),)  # type: ignore[arg-type]

    async def get(self, id: int) -> Department | None:
        department = await super().get(id)
        for doctor in department.doctors if department else ():
            # SQLAlchemy does not follow the cycle back by itself.
            set_committed_value(doctor, "department", department)
        return department

    async def list(self, page: PageParams) -> Page[Department]:
        return await self.paginate(select(Department).order_by(orm.departments.c.name), page)


class SARoleRepository(SARepository[Role, int], IRoleRepository):
    entity = Role

    async def list(self, page: PageParams) -> Page[Role]:
        return await self.paginate(select(Role).order_by(orm.roles.c.role_id), page)


class SAPermissionRepository(SARepository[Permission, int], IPermissionRepository):
    entity = Permission

    async def get_many(self, ids: Collection[int]) -> list[Permission]:
        return [*await self._session.scalars(select(Permission).where(orm.permissions.c.permission_id.in_(ids)))]

    async def list(self, page: PageParams) -> Page[Permission]:
        return await self.paginate(select(Permission).order_by(orm.permissions.c.permission_id), page)


class SADoctorRepository(SARepository[Doctor, uuid.UUID], IDoctorRepository):
    entity = Doctor
    options = (selectinload(Doctor.patients),)  # type: ignore[arg-type]

    async def get_for_auth(self, id: uuid.UUID) -> Doctor | None:
        return await self._session.get(Doctor, id)

    async def get_by_login(self, login: str) -> Doctor | None:
        columns = orm.doctors.c
        return await self._session.scalar(
            select(Doctor).where(or_(columns.email == login, columns.phone_number == login)).limit(1)
        )

    async def search(self, text: str, page: PageParams) -> Page[Doctor]:
        columns = orm.doctors.c
        fields = ["last_name", "first_name", "middle_name", "phone_number", "email", "specialization"]
        stmt = select(Doctor).order_by(columns.last_name, columns.first_name, columns.doctor_id)
        return await self.paginate(match_words(stmt, orm.doctors, fields, text), page)


class SAPatientRepository(SARepository[Patient, uuid.UUID], IPatientRepository):
    entity = Patient

    async def search(self, text: str, page: PageParams) -> Page[Patient]:
        columns = orm.patients.c
        fields = ["last_name", "first_name", "middle_name", "phone_number", "email"]
        stmt = select(Patient).order_by(columns.last_name, columns.first_name, columns.patient_id)
        return await self.paginate(match_words(stmt, orm.patients, fields, text), page)


class SARecordRepository(SARepository[MedicalRecord, uuid.UUID], IRecordRepository):
    entity = MedicalRecord

    async def find(self, filter: RecordFilter, page: PageParams) -> Page[MedicalRecord]:
        columns = orm.medical_records.c
        stmt = select(MedicalRecord).options(raiseload(MedicalRecord.transcriptions))  # type: ignore[arg-type]
        if filter.patient_id is not None:
            stmt = stmt.where(columns.patient_id == filter.patient_id)
        if filter.doctor_id is not None:
            stmt = stmt.where(columns.doctor_id == filter.doctor_id)
        if filter.department_id is not None:
            stmt = stmt.where(columns.department_id == filter.department_id)
        if filter.since is not None:
            stmt = stmt.where(columns.examination_date >= filter.since)
        if filter.before is not None:
            stmt = stmt.where(columns.examination_date < filter.before)
        return await self.paginate(stmt.order_by(columns.examination_date.desc(), columns.record_id), page)


class SATranscriptionRepository(SARepository[Transcription, tuple[int, uuid.UUID]], ITranscriptionRepository):
    entity = Transcription

    async def list(self, record_id: uuid.UUID, page: PageParams) -> Page[Transcription]:
        columns = orm.transcriptions.c
        stmt = select(Transcription).where(columns.record_id == record_id).order_by(columns.transcription_id)
        return await self.paginate(stmt, page)

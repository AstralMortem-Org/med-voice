"""Tables of one clinic. They name no schema: the unit of work picks the clinic."""

from sqlalchemy import (
    JSON,
    UUID,
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from clinic.domain.entities import Department, Doctor, MedicalRecord, Patient, Permission, Role, Transcription
from clinic.domain.enums import Gender
from shared.infrastructure.db import mapper_registry, timestamps

metadata = mapper_registry.metadata


def person() -> tuple[Column, ...]:
    return (
        Column("first_name", String(100), nullable=False),
        Column("last_name", String(100), nullable=False),
        Column("middle_name", String(100), nullable=False),
        Column("phone_number", String(15), nullable=False, unique=True, index=True),
        Column("birth_data", Date, nullable=False),
        Column("gender", Enum(Gender), nullable=False),
        Column("is_active", Boolean, nullable=False),
    )


role_permissions = Table(
    "role_permissions",
    metadata,
    Column("role_id", ForeignKey("roles.role_id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", ForeignKey("permissions.permission_id", ondelete="CASCADE"), primary_key=True),
    *timestamps(),
)
roles = Table(
    "roles",
    metadata,
    Column("role_id", Integer, primary_key=True),
    Column("name", String(100), nullable=False, unique=True, index=True),
    *timestamps(),
)
permissions = Table(
    "permissions",
    metadata,
    Column("permission_id", Integer, primary_key=True),
    Column("resource", String(100), nullable=False),
    Column("action", String(50), nullable=False),
    *timestamps(),
    UniqueConstraint("resource", "action", name="uq_resource_action"),
)
departments = Table(
    "departments",
    metadata,
    Column("department_id", Integer, primary_key=True),
    Column("name", String(100), nullable=False, unique=True, index=True),
    Column("description", Text),
    Column("contact_phone", String(15)),
    *timestamps(),
)
doctors = Table(
    "doctors",
    metadata,
    Column("doctor_id", UUID(as_uuid=True), primary_key=True),
    *person(),
    Column("email", String(150), nullable=False, unique=True, index=True),
    Column("hashed_password", Text, nullable=False),
    Column("specialization", String(100), nullable=False),
    Column("department_id", ForeignKey("departments.department_id")),
    Column("role_id", ForeignKey("roles.role_id"), nullable=False),
    *timestamps(),
)
patients = Table(
    "patients",
    metadata,
    Column("patient_id", UUID(as_uuid=True), primary_key=True),
    *person(),
    Column("email", String(150), unique=True, index=True),
    Column("address", Text, nullable=False),
    *timestamps(),
)
medical_records = Table(
    "medical_records",
    metadata,
    Column("record_id", UUID(as_uuid=True), primary_key=True),
    Column("patient_id", ForeignKey("patients.patient_id"), nullable=False),
    Column("doctor_id", ForeignKey("doctors.doctor_id"), nullable=False),
    Column("department_id", ForeignKey("departments.department_id"), nullable=False),
    Column("examination_date", DateTime, nullable=False),
    *timestamps(),
)
transcriptions = Table(
    "medical_record_transcriptions",
    metadata,
    Column("transcription_id", Integer, primary_key=True, autoincrement=True),
    Column("record_id", ForeignKey("medical_records.record_id"), primary_key=True),
    Column("audio_url", Text, nullable=False),
    Column("audio_duration", Integer, nullable=False),
    Column("transcription_text", Text, nullable=False),
    Column("is_processed", Boolean, nullable=False),
    Column("asr_model", String(100), nullable=False),
    Column("asr_config", JSON, nullable=False),
    Column("language", String(2), nullable=False),
    *timestamps(),
)

# "raise": loaded only by the queries that need it, see the repositories.
mapper_registry.map_imperatively(Permission, permissions)
mapper_registry.map_imperatively(
    Role, roles, properties={"permissions": relationship(Permission, secondary=role_permissions, lazy="selectin")}
)
mapper_registry.map_imperatively(
    Department,
    departments,
    properties={"doctors": relationship(Doctor, lazy="raise", back_populates="department")},
)
mapper_registry.map_imperatively(
    Doctor,
    doctors,
    properties={
        "role": relationship(Role, lazy="joined"),
        "department": relationship(Department, lazy="selectin", back_populates="doctors"),
        # Writable, this relationship would make SQLAlchemy delete the doctor's medical records.
        "patients": relationship(Patient, lazy="raise", secondary=medical_records, viewonly=True),
    },
)
mapper_registry.map_imperatively(Patient, patients)
mapper_registry.map_imperatively(Transcription, transcriptions)
mapper_registry.map_imperatively(
    MedicalRecord,
    medical_records,
    properties={
        "patient": relationship(Patient, lazy="joined", viewonly=True),
        "doctor": relationship(Doctor, lazy="joined", viewonly=True),
        "department": relationship(Department, lazy="joined", viewonly=True),
        "transcriptions": relationship(
            Transcription,
            lazy="selectin",
            order_by=transcriptions.c.transcription_id,
            # The database refuses to delete a record that still has transcriptions.
            passive_deletes="all",
        ),
    },
)
